from __future__ import annotations
from pathlib import Path
import threading

import pytest
from nexus.core.hand_tracker import HandTracker


class FakeResponse:
    def __init__(self,payload:bytes,total:int,offset:int):
        self.payload=payload; self.position=0; self.status=206
        self.headers={"Content-Range":f"bytes {offset}-{total-1}/{total}",
                      "Content-Length":str(len(payload))}
    def read(self,size):
        chunk=self.payload[self.position:self.position+size]
        self.position+=len(chunk)
        return chunk
    def close(self):pass
    def __enter__(self):return self
    def __exit__(self,*args):self.close()


def test_model_downloader_resumes_partial_range(monkeypatch,tmp_path:Path):
    target=tmp_path/"hand_landmarker.task"
    partial=target.with_suffix(".task.download")
    prefix=b"partial"
    partial.write_bytes(prefix)
    payload=b"x"*1_000_001
    total=len(prefix)+len(payload)
    response=FakeResponse(payload,total,len(prefix))
    requests=[]
    def fake_urlopen(request,timeout):
        requests.append((request,timeout))
        return response
    monkeypatch.setattr("nexus.core.hand_tracker.urlopen",fake_urlopen)
    result=HandTracker.ensure_model(target)
    assert result==target and target.stat().st_size==total
    assert not partial.exists()
    assert requests[0][0].get_header("Range")==f"bytes={len(prefix)}-"


def test_model_download_cancel_keeps_partial_for_next_start(monkeypatch,tmp_path:Path):
    target=tmp_path/"hand_landmarker.task"
    partial=target.with_suffix(".task.download")
    partial.write_bytes(b"saved progress")
    cancel=threading.Event(); cancel.set()
    def unexpected(*args,**kwargs):raise AssertionError("cancel should be checked before network access")
    monkeypatch.setattr("nexus.core.hand_tracker.urlopen",unexpected)
    with pytest.raises(RuntimeError,match="partial data kept"):
        HandTracker.ensure_model(target,cancel_event=cancel)
    assert partial.read_bytes()==b"saved progress"

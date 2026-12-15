# NEXUS

**NEXUS** is a local-first Windows desktop application for webcam hand tracking, gesture-controlled mouse interaction, drawing, an OpenGL scene gallery, and configurable application launching. It is built with Python, OpenCV, MediaPipe Tasks, PySide6, NumPy, and PyOpenGL.

> **Hardware-dependent validation:** The 22 automated tests pass in this Linux sandbox, including a headless PySide6 shell test, fake-camera startup/shutdown/reconnection, and all 20 scene builders. I separately smoke-tested MediaPipe Tasks initialization and inference on a blank local frame. I also confirmed that pip resolves the pinned dependency range to Windows CPython 3.11 wheels (MediaPipe 0.10.35, OpenCV 4.11, NumPy 1.26, PySide6 6.12). I cannot access the target MSI laptop, Windows User32 input APIs, physical webcam, CUDA installation, or its graphics driver from this workspace. Real camera accuracy, Windows input behavior, and RTX/OpenGL performance must still be checked on the target computer. NEXUS does not claim perfect tracking accuracy.

## Features

- **Local webcam pipeline:** OpenCV camera worker, up to two MediaPipe 21-point hands, handedness confidence, nearest-centroid identity matching, per-landmark One Euro smoothing, pinch hysteresis, temporal gesture validation, swipe/palm rotation events, and temporary track-loss cleanup.
- **Native interface:** Dashboard, live tracking diagnostics, mouse control, gesture mappings, drawing studio, 3D universe, visual effects, application launcher, and persistent settings.
- **Desktop input (opt-in):** Index pointing moves the cursor; index-thumb pinch clicks; a held pinch drags; thumb-middle pinch right-clicks; two-finger vertical motion scrolls; open palm pauses. Mouse control is disarmed on every startup. Tracking loss, camera shutdown, and emergency stop release a held button.
- **Drawing studio:** Pinch-to-draw, two-hand strokes, color palette and custom RGB picker, brush sizing, eraser, line/circle/rectangle/triangle/arrow tools, conservative auto-shape correction, undo/redo, clear confirmation, neon strokes, PNG export, and manual mouse drawing.
- **20 genuine 3D scenes:** Procedural OpenGL meshes and scene implementations for Earth, gaming laptop, holographic desktop, motherboard, CPU, GPU, network, cybersecurity globe, virtual keyboard, code universe, storage, memory, server room, robotic hand, particle universe, audio visualizer, time control, solar system, molecules, and command center. Drag with the mouse or pinch and move to rotate; two hands orbit and zoom.
- **Visual effects:** Landmark skeletons, fingertip trails, pinch activation waves, and a gesture-reactive particle/grid field.
- **Application launcher:** Only user-selected executable paths are added. Launch requests use `shell=False` and require a confirmation dialog. The hand flow is select with one index pinch, then pinch the same item again within four seconds to request confirmation.
- **Safety and privacy:** Camera does not start automatically. Frames are not recorded or transmitted. The first run downloads only the official MediaPipe hand model to the per-user data folder; no video or landmarks leave the computer. `Ctrl+Alt+Shift+X` is a Windows-global emergency stop while NEXUS is running; the same shortcut works when the application is focused on other platforms.

## Requirements and compatibility

- Windows 11 64-bit recommended; CPython **3.11 x64** is the safest compatibility choice. Python 3.12 may work depending on current MediaPipe wheels. Avoid Python 3.13 unless all pinned project dependencies publish compatible wheels.
- A webcam and current Intel/NVIDIA graphics drivers.
- The MediaPipe hand model is fetched once from Google's public MediaPipe model storage on first camera startup and saved under `%APPDATA%\NEXUS\models\hand_landmarker.task`. To remain fully offline, download that model through an approved channel and set `model_path` in `%APPDATA%\NEXUS\settings.json`.
- **CUDA:** MediaPipe Tasks is configured for its reliable CPU path; installing CUDA 13 does not automatically accelerate this model. The OpenGL renderer uses the active graphics driver. Camera inference and scene rendering are separate from the UI thread. If the installed MediaPipe build later offers a compatible GPU delegate, it can be added without changing the gesture/control interfaces.

## Install

Open PowerShell in the project directory:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks environment activation, use `\.venv\Scripts\python.exe -m pip install -r requirements.txt` and `\.venv\Scripts\python.exe main.py` instead. On a non-Windows development machine, use an OS-appropriate virtual environment; desktop injection on non-Windows requires optional `pyautogui` and a graphical session.

## Start NEXUS

```powershell
python main.py
```

The dashboard opens with the camera off and mouse input disarmed. Click **Enable camera** to open the chosen webcam. On the first start, the app may download the hand model; allow network access to `storage.googleapis.com` for that one model download, or set a local model path. A green camera status and detected hand count confirm the actual local camera pipeline is running.

## Camera setup and calibration

1. Open **Settings** and select a camera device index (usually `0`) and resolution. The camera page uses DirectShow first on Windows, then Media Foundation fallback.
2. Ensure Windows **Settings → Privacy & security → Camera** permits desktop apps to use the webcam. Close apps that may own the camera exclusively.
3. Click **Enable camera**. Use **Live Tracking** to inspect landmark positions, handedness, confidence, finger states, and FPS (measured from processed frames).
4. Open **Mouse Control → Calibrate screen boundaries**. Position the fingertip at the camera-space locations that correspond to the top-left and bottom-right screen edges, capturing each in sequence. Settings also allow sensitivity and dead-zone adjustments.
5. For poor framing, improve lighting, keep the whole palm visible, reduce backlight, and try 640×480 or a lower processing FPS.

## Mouse controls and emergency safety

Mouse control requires an explicit **Arm mouse control** action. NEXUS will not arm automatically after restart.

| Gesture | Action |
|---|---|
| Index finger extended | Move cursor |
| Thumb + index pinch then release | Left click |
| Hold thumb + index pinch | Begin drag; release to drop |
| Thumb + middle pinch then release | Right click |
| Index + middle fingers, move vertically | Scroll |
| Open palm | Pause cursor interaction |
| Closed fist held for the configured safety interval | Lock/disarm interaction (when mapped to `interaction_lock`) |

The built-in safety shortcut is **Ctrl+Alt+Shift+X**. It globally disarms simulated input on Windows, releases held mouse buttons, and requires a manual re-arm. Clicking **Emergency stop** or stopping the camera does the same. If tracking disappears or the camera disconnects, an active drag is released. Confirm mouse behavior slowly before using gestures over unsaved work.

## One-hand and two-hand interaction

NEXUS identifies up to two hands and prefers a confident right-hand track for mouse control. A single hand can point, pinch, draw, and manipulate the scene. In the 3D universe, a stable index-thumb pinch plus hand movement rotates the camera; two visible hands alter the view midpoint and their separation changes zoom. The robotic-hand scene maps the 21 local landmarks into articulated 3D joints. Drawing Studio accepts two simultaneous pinching hands; the second track uses a contrasting color.

## Drawing studio

1. Open **Drawing Studio** and keep the hand visible.
2. Select pen, eraser, line, circle/ellipse, rectangle, triangle, or arrow; select a preset or custom color and brush width.
3. Pinch thumb and index to begin a stroke; release to finish. The canvas also supports ordinary mouse drawing.
4. Enable **Auto-shape** to snap high-confidence freehand lines/shapes; ambiguous paths remain freehand.
5. Use Undo/Redo, confirm Clear, or export the visible canvas as an antialiased PNG.

## 3D Universe and effects

Choose any of the 20 scene-specific procedural models from the scene selector. They are assembled from real sphere, box, cylinder, torus, line, and point geometry and rendered through a compatibility-profile OpenGL context; they are not prerecorded images. Use mouse drag/wheel when hands are unavailable. Scene quality can be changed in Settings or in the scene page. The Audio Visualizer is a procedural spectrum that responds to hand movement; the microphone is intentionally not accessed. The cybersecurity scene is simulated and makes no network connections.

## Configure gestures and applications

- In **Gesture Studio**, select a safe action mapping or use the finger toggles to create a custom combination. Mappings are inert labels handled by explicit NEXUS code; arbitrary Python or shell commands are never evaluated. Swipes can move between 3D scenes and effects can be toggled. Keyboard shortcuts are restricted to an allowlist and require the explicit shortcut opt-in. `select_item` asks for confirmation before launching the currently selected configured app. Open-palm pause and sustained-fist lock are enforced in the mouse safety path.
- In **Application Launcher**, use **Add executable** to choose a program. NEXUS does not guess installed paths. A launch button or two-stage gesture asks for confirmation before calling the configured executable with `shell=False`. Do not configure untrusted executables.
- Settings are stored per-user (`%APPDATA%\NEXUS\settings.json` on Windows); camera frames, video recordings, and drawings are not written automatically. Drawing PNG files are saved only when exported.

## Automated tests

The tests cover landmark/finger geometry, gesture priority and temporal stability, swipes/circles/two-hand rotation, One Euro filtering, screen mapping/calibration, drawing tools/shape correction/PNG export, emergency safety and mouse-button release, application path validation, fake-camera startup/shutdown/reconnection, the headless PySide6 page shell, virtual-key selection, custom gesture combinations, and construction of all 20 3D scenes.

```powershell
python -m pytest -q
```

The automated suite does not open a real webcam, inject Windows input, benchmark a laptop GPU, or validate a physical OpenGL driver. Verify those components with the live hardware checklist above.

## Troubleshooting

- **`Could not open webcam`:** check the selected index, Windows camera privacy settings, webcam switch/Fn key, and other apps holding the camera. Try another index or 640×480.
- **MediaPipe model missing/offline:** NEXUS stores a partial model transfer as `hand_landmarker.task.download` and resumes it when you click **Enable camera** again. The complete default path is `%APPDATA%\NEXUS\models\hand_landmarker.task`. To resume manually in PowerShell (does not reinstall Python packages):

  ```powershell
  $dir = Join-Path $env:APPDATA 'NEXUS\models'
  New-Item -ItemType Directory -Force -Path $dir | Out-Null
  $model = Join-Path $dir 'hand_landmarker.task'
  $partial = $model + '.download'
  curl.exe -L --fail --retry 20 --retry-delay 5 -C - -o $partial 'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task'
  if ($LASTEXITCODE -eq 0) { Move-Item -Force $partial $model } else { Write-Warning 'Partial file kept; run the same command again to resume.' }
  Get-Item $model | Select-Object FullName, Length
  ```

  `-C -` resumes an existing partial file. You can run the command again after an interruption, or download that one file on another network/computer and copy it to the shown path. The app requires a valid model file to track hands; pip dependencies alone do not include it.
- **MediaPipe installation fails:** use 64-bit CPython 3.11, recreate the virtual environment, update pip, then reinstall requirements. Wheels and Python-version support evolve; use versions that MediaPipe publishes for your interpreter.
- **Poor tracking:** use diffuse light, face the camera, keep fingers/palm visible, avoid a busy background, lower camera resolution/FPS if CPU-bound, and increase Settings → smoothing slightly.
- **Low FPS:** test 640×480, close unnecessary camera/graphics apps, set scene quality to 1, and use the NVIDIA driver’s normal hybrid-graphics settings. Tracking is CPU-based by default even on CUDA systems.
- **OpenGL black screen:** update Intel/NVIDIA drivers, install PyOpenGL, try the integrated graphics path, and test quality 1. The app displays a fallback message if PyOpenGL is absent.
- **Mouse control unavailable on Linux/macOS:** the product targets Windows and uses User32 APIs there. The optional `pyautogui` fallback requires a desktop session and explicit install.
- **Emergency shortcut conflict:** Windows-global registration can fail if another application owns `Ctrl+Alt+Shift+X`; the in-app Emergency stop button remains available.

## Project structure

```text
main.py
nexus/
  config.py
  core/          camera, MediaPipe tracking, landmark math, smoothing, gesture validation, calibration
  control/       Win32/non-Windows mouse backend, safety, keyboard allowlist, app launcher
  drawing/       drawing state, shape recognition, PNG export
  graphics/      mesh geometry, OpenGL renderer, effects, 20 dedicated scenes
  ui/            PySide6 pages and native application shell
  utils/         path and system telemetry helpers
assets/models/   reserved for optional user-supplied local model (not committed)
tests/
```

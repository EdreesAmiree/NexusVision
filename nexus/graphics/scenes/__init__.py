"""Dedicated procedural scene implementations for the NEXUS 3D universe."""
from .earth import HolographicEarthScene
from .gaming_laptop import GamingLaptopScene
from .desktop import HolographicDesktopScene
from .motherboard import MotherboardScene
from .cpu import CPUExplorerScene
from .gpu import GPUExplorerScene
from .network import NetworkUniverseScene
from .cybersecurity import CybersecurityGlobeScene
from .keyboard import VirtualKeyboardScene
from .code_universe import CodeUniverseScene
from .storage import StorageExplorerScene
from .memory import MemoryVisualizationScene
from .server_room import ServerRoomScene
from .robotic_hand import RoboticHandScene
from .particles import ParticleUniverseScene
from .audio import AudioVisualizerScene
from .time import TimeControlScene
from .solar_system import SolarSystemScene
from .molecules import MolecularExplorerScene
from .command_center import CommandCenterScene

SCENE_CLASSES = (
    HolographicEarthScene, GamingLaptopScene, HolographicDesktopScene,
    MotherboardScene, CPUExplorerScene, GPUExplorerScene, NetworkUniverseScene,
    CybersecurityGlobeScene, VirtualKeyboardScene, CodeUniverseScene,
    StorageExplorerScene, MemoryVisualizationScene, ServerRoomScene,
    RoboticHandScene, ParticleUniverseScene, AudioVisualizerScene,
    TimeControlScene, SolarSystemScene, MolecularExplorerScene, CommandCenterScene,
)
SCENE_NAMES = tuple(scene.title for scene in SCENE_CLASSES)

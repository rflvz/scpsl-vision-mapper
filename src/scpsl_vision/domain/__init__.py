"""Pure domain core. No PyTorch / OpenCV / mss imports allowed here."""

from scpsl_vision.domain.direction import Direction
from scpsl_vision.domain.room_type import RoomType

__all__ = ["Direction", "RoomType"]

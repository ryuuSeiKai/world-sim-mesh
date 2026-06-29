from abc import ABC, abstractmethod


class MeshAdapter(ABC):
    @abstractmethod
    async def image_to_mesh(self, image_bytes: bytes) -> str:
        pass

import mimetypes
import asyncio


class LocalFile:

    def __init__(self, file_path: str):
        self.file_path = file_path
        self.filename = file_path.split("/")[-1]
        self.content_type = (
            mimetypes.guess_type(file_path)[0] or "application/octet-stream"
        )
        self.file = None

    async def open(self):
        if self.file is None:
            loop = asyncio.get_running_loop()
            self.file = await loop.run_in_executor(
                None, lambda: open(self.file_path, "rb")
            )

    async def read(self):
        loop = asyncio.get_running_loop()
        with open(self.file_path, "rb") as f:
            return await loop.run_in_executor(None, f.read)

    async def close(self):
        self.file.close()

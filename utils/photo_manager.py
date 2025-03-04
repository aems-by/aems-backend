import os
import uuid
from fastapi import UploadFile, HTTPException
from starlette import status
from PIL import Image
import asyncio
import io


class PhotoManager():
    def __init__(self):
        self.__max_size_bytes = 209715200 # 200 MB
        self.__image_process_error = "proccessing image error"
        self.__image_size_exceeded = "exceeded image folder size (200 MB)"

    async def process_and_save_images(self, photos: list[UploadFile], folder_path: str):
        files_data = await self.check_folder_size(photos, folder_path)        
        await asyncio.gather(*[self.save_photo(photo, folder_path) for _, photo in files_data])
    
    async def save_photo(self, file_data: bytes, folder_path: str):
        try:
            image = Image.open(io.BytesIO(file_data))
            
            file_name = f"photo_{uuid.uuid4().hex}.webp"
            file_path = os.path.join(folder_path, file_name)

            await asyncio.to_thread(image.save, file_path, format="WEBP", quality=10)

        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": self.__image_size_exceeded}
            )
    
    async def check_folder_size(self, photos: list[UploadFile], folder_path: str):
        folder_size = self.__get_total_folder_size(folder_path)
                
        files_data = []
        new_files_size = 0

        for photo in photos:
            contents = await photo.read()
            files_data.append((photo, contents))
            new_files_size += len(contents)

        if folder_size + new_files_size > self.__max_size_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": self.__image_size_exceeded},
            )
        
        return files_data

    def __get_total_folder_size(self, folder_path: str) -> int:
        total_size = 0
        for file in os.scandir(folder_path):
            if file.is_file():
                total_size += os.path.getsize(file.path)
        return total_size

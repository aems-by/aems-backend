import asyncio
import os
from datetime import datetime

from fastapi import HTTPException, UploadFile, BackgroundTasks
from starlette import status

from db.schemas.file_params.file_size_limits import FileSizeLimitBytes
from db.schemas.file_params.file_types import FileType

import pikepdf
import pdfkit

from config import get_settings

settings = get_settings()


class FileManager:
    def __init__(self):

        self.__invalid_file_extension = "invalid file extension"
        self.__file_size_error = "file is too large"

        self.__file_bytes = None
        self.__file_extension = None

    def validate_file_extension(self, filename: str, file_extensions: list[str]):
        if filename.split(".")[-1] not in file_extensions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": f"{self.__invalid_file_extension} accepted are {' '.join(file_extensions)}"
                },
            )

    def validate_file_size(self, file_size: int):
        if len(self.__file_bytes) > file_size:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": f"{self.__file_size_error} "
                             f"for images limit {FileSizeLimitBytes.IMG_limit.value}; "
                             f"for docs limit {FileSizeLimitBytes.DOC_limit.value}"
                },
            )

    async def get_file_info(self, file: UploadFile):
        self.__file_bytes = await file.read()
        self.__file_extension = file.filename.split(".")[-1]

    def save_file(self, save_path: str, background_tasks: BackgroundTasks):
        file_name = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        file_path_name = f"{save_path}/{file_name}.{self.__file_extension}"
        background_tasks.add_task(self.__save_file, file_path_name)
        return file_path_name

    async def create_final_protocol(self, file_path: str, html_data: str, num_columns: int):
        if num_columns <= 8:
            options = {
                'page-size': 'A4',
                'orientation': 'Landscape',
                'enable-local-file-access': True,
            }
        elif num_columns <= 12:
            options = {
                'page-size': 'A3',
                'orientation': 'Landscape',
                'enable-local-file-access': True,
            }
        else:
            options = {
                'page-size': 'A2',
                'orientation': 'Landscape',
                'enable-local-file-access': True,
            }

        await self.__generate_pdf(file_path, html_data, options)

        await self.__protect_pdf(file_path)

    async def __generate_pdf(self, file_path: str, html_data: str, options: dict):
        pdfkit.from_string(
            html_data,
            options=options,
            output_path=file_path,
            configuration=pdfkit.configuration(
                wkhtmltopdf=settings.path_to_wkhtmltopdf
            ),
        )

    async def __protect_pdf(self, pdf_path):
        await asyncio.to_thread(self._sync_protect_pdf, pdf_path)

    def _sync_protect_pdf(self, pdf_path):
        with pikepdf.open(pdf_path, allow_overwriting_input=True) as pdf:
            pdf.save(
                pdf_path,
                encryption=pikepdf.Encryption(
                    allow=pikepdf.Permissions(
                        modify_form=False,
                        modify_other=False,
                        modify_assembly=False,
                        modify_annotation=False,
                    )
                ),
            )

    async def __save_file(self, file_path_name: str):
        async with open(file_path_name, "wb") as buffer:
            buffer.write(self.__file_bytes)

    async def delete_file(self, delete_path: str, background_tasks: BackgroundTasks):
        background_tasks.add_task(self.__delete_file, delete_path)

    async def __delete_file(self, file_path_name: str):
        try:
            os.remove(file_path_name)
        except FileNotFoundError:
            print("not fonud")

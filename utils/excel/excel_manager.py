import os
from datetime import datetime

import pandas as pd
from fastapi import BackgroundTasks
from openpyxl import Workbook
from openpyxl.drawing.image import Image
from openpyxl.styles import Font, Alignment
from openpyxl.utils import get_column_letter
from starlette.responses import FileResponse

from config import get_settings
from db.models.event import Event
from db.models.nomination import Nomination
from managers.file_manager import FileManager


class BaseExcelManager:
    def __init__(self, data, judges, nomination: type(Nomination), event: type(Event)):
        self.data = data
        self.judges = judges

        self.__nomination = nomination
        self.__event = event
        self.file_folder = os.path.join("static", "files")

        self.__system_name = "Республиканская единая система\nудаленной регистрации соревнований\n(championships.by)"
        self._participants_list_name = None  # Use single underscore (_), not double (__)

        self.settings = get_settings()
        self.__file_manager = FileManager()

    async def generate_excel(self, background_tasks: BackgroundTasks):
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        file_name = self._participants_list_name + f"{timestamp}"
        file_path = os.path.join(self.file_folder, file_name)

        rows = self._prepare_data()
        df = self.__create_dataframe(rows)
        wb, ws = self.__initialize_workbook()
        self.__add_logo_and_header(ws)
        self._populate_worksheet(ws, df)
        self.__add_judges_footer(ws)
        self.__update_alignment(ws)

        self.__save_workbook(wb, file_path)
        await self.__file_manager.delete_file(file_path, background_tasks)

        return FileResponse(
            file_path,
            filename=file_name,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    def __create_dataframe(self, rows):
        return pd.DataFrame(rows, columns=self._table_columns)

    def __initialize_workbook(self):
        wb = Workbook()
        ws = wb.active
        ws.title = self._ws_title
        ws.page_setup.paperSize = ws.PAPERSIZE_A4
        ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
        ws.page_setup.scale = 70
        return wb, ws

    def __add_logo_and_header(self, ws):
        absolute_logo_path = os.path.abspath(self.settings.path_to_logo)
        logo = Image(absolute_logo_path)
        logo.width, logo.height = 65, 65

        merge_range = f'A1:{get_column_letter(len(self._table_columns))}1'
        ws.merge_cells(merge_range)
        ws.add_image(logo, 'A1')
        ws.row_dimensions[1].height = 65
        ws['A1'] = self.__system_name
        ws['A1'].font = Font(size=12)

        ws.merge_cells(f'A2:{get_column_letter(len(self._table_columns))}2')
        ws['A2'] = self.__event.name
        ws['A2'].font = Font(size=14, bold=True)
        ws.row_dimensions[2].height = 30

        ws.merge_cells(f'A3:{get_column_letter(len(self._table_columns))}3')
        ws['A3'] = self.__nomination.name
        ws['A3'].font = Font(size=12, bold=True)
        ws.row_dimensions[3].height = 30

        ws.merge_cells(f'A4:{get_column_letter(len(self._table_columns))}4')
        ws['A4'] = self._ws_title
        ws['A4'].font = Font(size=12, bold=True)
        ws.row_dimensions[4].height = 30

    def __add_judges_footer(self, ws):
        judge_names = ", ".join(
            f"{j.second_name} {j.first_name} {j.third_name}" for j in self.judges
        )

        judge_cell = f"A{ws.max_row + 2}"
        ws.merge_cells(f"A{ws.max_row + 2}:{get_column_letter(len(self._table_columns))}{ws.max_row + 2}")
        ws[judge_cell] = f"Судьи: {judge_names}"
        ws[judge_cell].font = Font(size=12, bold=True)
        ws[judge_cell].alignment = Alignment(wrap_text=True, vertical="center")
        ws.row_dimensions[ws.max_row].height = 50

    def __update_alignment(self, ws):
        ws['A1'].alignment = Alignment(indent=7, wrap_text=True, vertical="top")
        ws['A2'].alignment = Alignment(horizontal="center", vertical="center")
        ws['A3'].alignment = Alignment(horizontal="center", vertical="center")

    def __save_workbook(self, wb, file_path):
        wb.save(file_path)

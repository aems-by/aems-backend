import os
from datetime import datetime

import pandas as pd
from fastapi import BackgroundTasks
from openpyxl import Workbook
from openpyxl.drawing.image import Image
from openpyxl.styles import Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from starlette.responses import FileResponse

from config import get_settings
from db.models.event import Event
from db.models.nomination import Nomination
from managers.file_manager import FileManager


class ExcelManager:
    def __init__(self, data, judges, nomination: type(Nomination), event: type(Event)):
        self.data = data
        self.judges = judges

        self.__nomination = nomination
        self.__event = event
        self.file_folder = os.path.join("static", "files")

        self.__participants_list_name = "Участники соревнования "
        self.__table_columns = [
            "Команда", "Участник", "Учреждение образования", "Учреждение дополнительного образования",
            "Оборудование", "Программное обеспечение", "ФИО педагога"
        ]
        self.__ws_title = "Участники соревнования"
        self.__system_name = "Республиканская единая система\nудаленной регистрации соревнований\n(championships.by)"

        self.settings = get_settings()
        self.__file_manager = FileManager()

    def generate_excel(self, background_tasks: BackgroundTasks):
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        file_name = self.__participants_list_name + f"{timestamp}"
        file_path = os.path.join(self.file_folder, file_name)

        rows = self.__prepare_data()
        df = self.__create_dataframe(rows)
        wb, ws = self.__initialize_workbook()
        self.__add_logo_and_header(ws)
        self.__populate_worksheet(ws, df)
        self.__add_judges_footer(ws)
        self.__update_alignment(ws)

        self.__save_workbook(wb, file_path)
        self.__file_manager.delete_file(file_path, background_tasks)

        return FileResponse(
            file_path,
            filename=file_name,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    def __prepare_data(self):
        rows = []
        for entry in self.data:
            team = entry["team"]
            team_name = team["name"]
            for participant in team["participants"]:
                p_data = participant["participant_data"]
                p_additional = participant["participant_additional_data"]
                full_name = f"{p_data.second_name} {p_data.first_name} {p_data.third_name}"
                edu_inst = p_additional["educational_institution"]["educational_institution"]
                additional_edu_inst = p_additional["educational_institution"]["additional_educational_institution"]
                equipments = ", ".join([eq.equipment for eq in p_additional["equipments"]]) if p_additional[
                    "equipments"] else ""
                softwares = ", ".join([sw.software for sw in p_additional["softwares"]]) if p_additional[
                    "softwares"] else ""
                supervisor = (
                    f"{p_additional['supervisor_data']['supervisor_second_name']} "
                    f"{p_additional['supervisor_data']['supervisor_first_name']} "
                    f"{p_additional['supervisor_data']['supervisor_third_name']}"
                )
                rows.append([team_name, full_name, edu_inst, additional_edu_inst, equipments, softwares, supervisor])
        return rows

    def __create_dataframe(self, rows):
        return pd.DataFrame(rows, columns=self.__table_columns)

    def __initialize_workbook(self):
        wb = Workbook()
        ws = wb.active
        ws.title = self.__ws_title
        ws.page_setup.paperSize = ws.PAPERSIZE_A4
        ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
        ws.page_setup.scale = 70
        return wb, ws

    def __add_logo_and_header(self, ws):
        absolute_logo_path = os.path.abspath(self.settings.path_to_logo)
        logo = Image(absolute_logo_path)
        logo.width, logo.height = 65, 65

        ws.merge_cells('A1:G1')
        ws.add_image(logo, 'A1')
        ws.row_dimensions[1].height = 65
        ws['A1'] = self.__system_name
        ws['A1'].font = Font(size=12)

        ws.merge_cells('A2:G2')
        ws['A2'] = self.__event.name
        ws['A2'].font = Font(size=14, bold=True)
        ws.row_dimensions[2].height = 30

        ws.merge_cells('A3:G3')
        ws['A3'] = self.__nomination.name
        ws['A3'].font = Font(size=12, bold=True)
        ws.row_dimensions[3].height = 30

        ws.merge_cells('A4:G4')
        ws['A4'] = self.__ws_title
        ws['A4'].font = Font(size=12, bold=True)
        ws.row_dimensions[4].height = 30

    def __populate_worksheet(self, ws, df):
        font_header = Font(bold=True)
        alignment = Alignment(wrap_text=True, horizontal="center", vertical="center")

        ws.append(df.columns.tolist())
        for col_num, col_name in enumerate(df.columns, start=1):
            cell = ws.cell(row=5, column=col_num, value=col_name)
            cell.font = font_header
            cell.alignment = alignment

        for row in df.itertuples(index=False):
            ws.append(row)

        for col_num, col_name in enumerate(df.columns, start=1):
            col_letter = get_column_letter(col_num)
            ws.column_dimensions[col_letter].width = 25
            for cell in ws[col_letter]:
                cell.alignment = Alignment(wrap_text=True, vertical="center")

        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        for row_num, row in enumerate(ws.iter_rows(), start=1):
            for col_num, cell in enumerate(row, start=1):
                if row_num > 4:
                    cell.border = thin_border

    def __add_judges_footer(self, ws):
        judge_names = ", ".join(
            f"{j.second_name} {j.first_name} {j.third_name}" for j in self.judges
        )

        judge_cell = f"A{ws.max_row + 2}"
        ws.merge_cells(f"A{ws.max_row + 2}:G{ws.max_row + 2}")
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

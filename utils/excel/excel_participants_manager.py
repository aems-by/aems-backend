from openpyxl.styles import Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from db.models.event import Event
from db.models.nomination import Nomination
from utils.excel.excel_manager import BaseExcelManager


class ExcelParticipantsManager(BaseExcelManager):
    def __init__(self, data, judges, nomination: type(Nomination), event: type(Event)):
        super().__init__(data, judges, nomination, event)

        self._participants_list_name = "Участники соревнования "
        self._ws_title = "Участники соревнования"
        self._table_columns = [
            "Команда", "Участник", "Учреждение образования", "Учреждение дополнительного образования",
            "Оборудование", "Программное обеспечение", "ФИО педагога"
        ]

    def _prepare_data(self):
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

    def _populate_worksheet(self, ws, df):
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

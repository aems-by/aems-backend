from openpyxl.styles import Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from db.models.event import Event
from db.models.nomination import Nomination
from utils.excel.excel_manager import BaseExcelManager


class ExcelProtocolManager(BaseExcelManager):
    def __init__(self, data, judges, nomination: type(Nomination), event: type(Event), criterias):
        super().__init__(data, judges, nomination, event)
        self.criterias = criterias

        self._participants_list_name = "Протокол соревнования "
        self._ws_title = "Протокол соревнования"
        self._table_columns = ["Команда"] + [criteria.name for criteria in criterias] + ["Итого"]

    def _prepare_data(self):
        rows = []
        for entry in self.data["team_data"]:
            team_name = entry["team_data"]["team_name"]
            row = [team_name]
            for criteria in entry["criterias"]:
                score = f"  / {criteria.max_score}"
                row.append(score)
            row.append("")
            rows.append(row)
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
            ws.column_dimensions[col_letter].width = 20
            for cell in ws[col_letter]:
                cell.alignment = Alignment(wrap_text=True, vertical="center")
                if isinstance(cell.value, str) and " / " in cell.value:
                    cell.alignment = Alignment(horizontal="center", vertical="center")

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

"""
Bulk user import from an Excel (.xlsx) file.

Expected columns (header row, case-insensitive, order doesn't matter):
    username, first_name, last_name, email, phone_number, group_names

`group_names` is a comma-separated list of TrainingGroup names that must
already exist (e.g. "Batch A, Sales Team"). Rows referencing an unknown
group are still imported, but that group assignment is skipped and
reported back to the admin.
"""

import openpyxl

from .forms import generate_temp_password
from .models import TrainingGroup, User


class ImportRowResult:
    def __init__(self, row_number, username, status, detail=''):
        self.row_number = row_number
        self.username = username
        self.status = status  # 'created' | 'skipped' | 'error'
        self.detail = detail


def _header_index_map(header_row):
    mapping = {}
    for idx, cell in enumerate(header_row):
        if cell.value:
            mapping[str(cell.value).strip().lower()] = idx
    return mapping


def import_users_from_excel(file_obj):
    """
    Returns (results: list[ImportRowResult], created_users: list[(User, raw_password)])
    """
    wb = openpyxl.load_workbook(file_obj, data_only=True)
    sheet = wb.active

    rows = list(sheet.iter_rows())
    if not rows:
        return [], []

    header_map = _header_index_map(rows[0])
    required = ['username']
    missing = [col for col in required if col not in header_map]
    if missing:
        raise ValueError(f"Missing required column(s): {', '.join(missing)}")

    def get(row, col_name, default=''):
        idx = header_map.get(col_name)
        if idx is None or idx >= len(row):
            return default
        val = row[idx].value
        return str(val).strip() if val is not None else default

    results = []
    created_users = []

    for row_number, row in enumerate(rows[1:], start=2):
        username = get(row, 'username')
        if not username:
            results.append(ImportRowResult(row_number, '(blank)', 'skipped', 'No username provided.'))
            continue

        if User.objects.filter(username=username).exists():
            results.append(ImportRowResult(row_number, username, 'skipped', 'Username already exists.'))
            continue

        try:
            raw_password = generate_temp_password()
            user = User(
                username=username,
                first_name=get(row, 'first_name'),
                last_name=get(row, 'last_name'),
                email=get(row, 'email'),
                phone_number=get(row, 'phone_number'),
            )
            user.set_password_and_store_plain(raw_password)
            user.save()

            group_names_raw = get(row, 'group_names')
            unknown_groups = []
            if group_names_raw:
                for name in [g.strip() for g in group_names_raw.split(',') if g.strip()]:
                    group = TrainingGroup.objects.filter(name__iexact=name).first()
                    if group:
                        user.groups_custom.add(group)
                    else:
                        unknown_groups.append(name)

            detail = ''
            if unknown_groups:
                detail = f"Unknown group(s) skipped: {', '.join(unknown_groups)}"

            results.append(ImportRowResult(row_number, username, 'created', detail))
            created_users.append((user, raw_password))

        except Exception as exc:
            results.append(ImportRowResult(row_number, username, 'error', str(exc)))

    return results, created_users

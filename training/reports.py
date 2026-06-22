"""
Attendance report export (Excel / CSV).
"""

import csv

import openpyxl
from django.http import HttpResponse


def _rows_for_session(live_session):
    header = ['Username', 'Full Name', 'Joined At', 'Left At', 'Duration (mins)']
    rows = [header]
    for record in live_session.attendance_records.select_related('user').order_by('joined_at'):
        duration_mins = round(record.duration_seconds / 60, 1) if record.duration_seconds else 0
        rows.append([
            record.user.username,
            record.user.get_full_name() or '',
            record.joined_at.strftime('%Y-%m-%d %H:%M:%S') if record.joined_at else '',
            record.left_at.strftime('%Y-%m-%d %H:%M:%S') if record.left_at else 'Still active',
            duration_mins,
        ])
    return rows


def export_attendance_csv(live_session):
    response = HttpResponse(content_type='text/csv')
    filename = f"attendance-{live_session.stream_key}.csv"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    writer = csv.writer(response)
    for row in _rows_for_session(live_session):
        writer.writerow(row)

    return response


def export_attendance_excel(live_session):
    wb = openpyxl.Workbook()
    sheet = wb.active
    sheet.title = "Attendance"

    for row in _rows_for_session(live_session):
        sheet.append(row)

    # Light header styling
    for cell in sheet[1]:
        cell.font = openpyxl.styles.Font(bold=True)

    sheet.column_dimensions['A'].width = 20
    sheet.column_dimensions['B'].width = 25
    sheet.column_dimensions['C'].width = 20
    sheet.column_dimensions['D'].width = 20
    sheet.column_dimensions['E'].width = 16

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    filename = f"attendance-{live_session.stream_key}.xlsx"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response

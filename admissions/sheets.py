"""Admin-only XLSX transfer. No macros, external links or calculated cells."""
from datetime import datetime
from io import BytesIO
from zipfile import ZipFile

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.http import HttpResponse
from django.utils import timezone

from .models import Lead, Enquiry, Note
from .intake import validate

COLUMNS = ["Name","Phone","Email","City","Course","Source","College","Consent"]
MAX_ROWS = 2000


def export_leads(query):
    from openpyxl import Workbook
    from openpyxl.cell import WriteOnlyCell
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    book=Workbook(write_only=True)
    sheet=book.create_sheet("Leads")
    sheet.freeze_panes="B2"
    sheet.sheet_view.showGridLines = False
    sheet.sheet_properties.tabColor = "6346D5"
    sheet.row_dimensions[1].height = 27
    sheet.sheet_format.defaultRowHeight = 20
    stripe = PatternFill("solid", fgColor="F3F5FC")
    from openpyxl.styles import Alignment
    align = Alignment(vertical="center", indent=1)
    count = 0
    headers=COLUMNS if query is None else COLUMNS+["Status","Counsellor","Follow-up IST","Created IST"]
    for i,width in enumerate([26,18,32,22,34,20,40,14,24,24,23,23][:len(headers)],1):
        sheet.column_dimensions[get_column_letter(i)].width=width

    def row(values, header=False):
        nonlocal count
        count += 1
        cells=[]
        for value in values:
            cell=WriteOnlyCell(sheet,value=value)
            if isinstance(value,str):
                cell.data_type="s"
            cell.alignment = align
            if count % 2 == 0:
                cell.fill = stripe
            if header:
                cell.font=Font(bold=True,color="FFFFFF")
                cell.fill=PatternFill("solid",fgColor="332A69")
            elif isinstance(value,datetime):
                cell.number_format="dd mmm yyyy hh:mm"
            cells.append(cell)
        sheet.append(cells)
    row(headers,True)
    if query is not None:
        from django.db.models import OuterRef, Subquery
        latest=Enquiry.objects.filter(lead_id=OuterRef("pk")).order_by("-created_at","-pk")
        records=query.annotate(**{f"export_{k}":Subquery(latest.values(k)[:1])
            for k in ("email","college","consent")})
        for lead in records.iterator(chunk_size=500):
            row([lead.last_name,lead.phone,lead.export_email,lead.last_city,lead.last_course,
                lead.last_source,lead.export_college,"Yes" if lead.export_consent else "No",
                lead.status,str(lead.assigned_to or ""),timezone.localtime(lead.follow_up).replace(tzinfo=None)
                if lead.follow_up else None,timezone.localtime(lead.created_at).replace(tzinfo=None)])
    sheet.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{count}"
    output=BytesIO()
    book.save(output)
    response=HttpResponse(output.getvalue(),content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"]='attachment; filename="career-jockey-%s.xlsx"' % ("template" if query is None else "leads")
    response["Cache-Control"]="private, no-store"
    return response


def rows_from(upload):
    from openpyxl import load_workbook
    if not upload or not upload.name.lower().endswith(".xlsx") or upload.size>2*1024*1024:
        raise ValueError("Choose an XLSX file up to 2 MB.")
    try:
        with ZipFile(upload) as package:
            if len(package.infolist())>100 or sum(x.file_size for x in package.infolist())>12*1024*1024:
                raise ValueError
            for part in package.infolist():
                if not part.filename.endswith((".xml",".rels")) or b"<!DOCTYPE" in package.read(part).upper():
                    raise ValueError
        upload.seek(0)
        book=load_workbook(upload,read_only=True,keep_links=False,data_only=False)
        try:
            if len(book.worksheets)!=1:
                raise ValueError
            sheet=book.active
            sheet.reset_dimensions()
            rows=[]
            for row in sheet.iter_rows(max_col=13):
                if len(rows)>MAX_ROWS or any(c.data_type in ("f","e") for c in row):
                    raise ValueError
                rows.append([str(c.value).strip() if c.value is not None else "" for c in row])
        finally:
            book.close()
    except Exception as exc:
        raise ValueError("Use a valid single-sheet XLSX template with up to 2,000 rows and no formulas.") from exc
    if not rows or rows[0][:8]!=COLUMNS:
        raise ValueError("Column headings must match the download template.")
    return rows[1:]


def import_leads(upload,user):
    from .catalog import available
    courses={code:(name,title) for code,name,title in available().values_list("code","college__name","title")}
    pending={}
    skipped=0
    for number,values in enumerate(rows_from(upload),2):
        if not any(values):
            continue
        name,phone,email,city,course,source,college,consent=values[:8]
        try:
            if len(college)>180 or chr(0) in college:
                raise ValueError("Invalid college name.")
            data=validate(dict(name=name,phone=phone,email=email,city=city,course=course,kind="Enquiry",
                utm_source=source or "Import",consent="on" if consent.lower()=="yes" else ""),courses)
            validate_email(email)
        except (ValueError,ValidationError) as exc:
            raise ValueError(f"Row {number}: {exc}") from exc
        data["college"]=college
        key=data.pop("phone")
        if key in pending:
            skipped+=1
        else:
            pending[key]=data
    if not pending:
        raise ValueError("No student rows found.")
    created=0
    with transaction.atomic():
        for phone,details in pending.items():
            lead,new=Lead.objects.get_or_create(phone=phone)
            if not new:
                skipped+=1
                continue
            created+=1
            Enquiry.objects.create(lead=lead,**details)
            Note.objects.create(lead=lead,author=user,text="Imported from Excel.")
    return created, skipped

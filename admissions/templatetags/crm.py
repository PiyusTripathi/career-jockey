from datetime import timedelta
from django import template
from django.db.models import Count, Q, Case, When, Value, CharField, OuterRef, Subquery
from django.utils import timezone
from admissions.models import Lead, Enquiry, Slot
from admissions.admin import scope

register=template.Library()


@register.simple_tag
def overview(user):
    now=timezone.now()
    start=timezone.localtime(now).replace(hour=0,minute=0,second=0,microsecond=0)
    leads=scope(Lead.objects.all(),user)
    enquiries=scope(Enquiry.objects.all(),user,"lead__assigned_to")
    slots=scope(Slot.objects.filter(state__in=["Booked","Completed"]),user,"counsellor")
    if not user.is_superuser:
        slots=slots.filter(enquiry__lead__assigned_to=user)
    stats=leads.aggregate(total=Count("pk"),admitted=Count("pk",filter=Q(status="Admitted")),
                          due=Count("pk",filter=Q(follow_up__lte=now)))
    today=enquiries.filter(created_at__gte=start,created_at__lt=start+timedelta(days=1)).count()
    channel=Case(When(utm_source__iregex=r"^(facebook|fb|meta|instagram|ig)( |$|_)",then=Value("Meta")),
                 When(utm_source__iregex=r"^(whatsapp|wa)( |$|_)",then=Value("WhatsApp")),
                 When(utm_source__iregex=r"^(youtube|yt)( |$|_)",then=Value("YouTube")),
                 When(utm_source__iexact="website",then=Value("Website")),
                 default=Value("Other"),output_field=CharField())
    sources=dict(enquiries.annotate(channel=channel).values("channel").annotate(n=Count("pk")).order_by().values_list("channel","n"))
    total=sum(sources.values())
    bars=[(name,sources.get(name,0),round(100*sources.get(name,0)/max(total,1))) for name in
          ("Website","Meta","WhatsApp","YouTube","Other")]
    last=Enquiry.objects.filter(lead=OuterRef("pk")).order_by("-created_at","-pk")
    queue=leads.filter(follow_up__isnull=False).annotate(student=Subquery(last.values("name")[:1])).order_by("follow_up")[:8]
    return dict(stats,today=today,bars=bars,queue=queue,now=now,bookings=slots.count(),
                upcoming=slots.filter(state="Booked",starts__gte=now).select_related("enquiry","counsellor")[:6],
                recent=enquiries.select_related("lead").order_by("-created_at")[:8])


@register.filter
def initials(name):
    parts = str(name or "").split()
    if not parts:
        return "?"
    return (parts[0][0] + (parts[-1][0] if len(parts) > 1 else "")).upper()


@register.simple_tag
def lead_board(cl):
    """Use the admin's own query strings for filtering, sorting and export."""
    now = timezone.now()
    stats = cl.root_queryset.aggregate(
        total=Count("pk"), new=Count("pk", filter=Q(status="New")),
        due=Count("pk", filter=Q(follow_up__lte=now)),
        admitted=Count("pk", filter=Q(status="Admitted")),
    )
    labels = {
        "status": ("Status", "layers"),
        "follow": ("Follow-up", "clock"),
        "enquiries__utm_source": ("Source", "globe"),
        "created_at": ("Date added", "calendar"),
        "assigned_to": ("Counsellor", "user"),
    }
    filters = []
    for spec in cl.filter_specs:
        key = getattr(spec, "parameter_name", None) or spec.field_path
        label, icon = labels[key]
        options = list(spec.choices(cl))
        options[0]["display"] = "Any " + label.lower()
        if key == "assigned_to":
            options[-1]["display"] = "Unassigned"
        active = next((c["display"] for c in options[1:] if c["selected"]), None)
        filters.append(dict(label=label, icon=icon, active=active, options=options))

    sorts = []
    for field, descending, label in [
        ("created_at", True, "Newest first"), ("created_at", False, "Oldest first"),
        ("student", False, "Name A to Z"), ("next_contact", False, "Next follow-up"),
    ]:
        order = ("-" if descending else "") + str(cl.list_display.index(field))
        sorts.append(dict(label=label, url=cl.get_query_string({"o": order}),
                          active=cl.params.get("o") == order))
    current = next((s["label"] for s in sorts if s["active"]), sorts[0]["label"])
    page_number = cl.page_num if cl.multi_page else 1
    pages = [(p, cl.get_query_string({"p":p}) if isinstance(p, int) else None)
             for p in cl.paginator.get_elided_page_range(page_number, on_each_side=1, on_ends=1)]
    return dict(stats, now=now, filters=filters, sorts=sorts, current=current, pages=pages,
                filtered=bool(cl.query or cl.has_active_filters),
                search_params=[(k,v) for k,values in cl.filter_params.items() if k!="q" for v in values],
                first=(page_number-1)*cl.list_per_page+1,
                last=min(page_number*cl.list_per_page,cl.result_count))


@register.simple_tag
def lead_history(lead):
    return {"notes": lead.notes.select_related("author").all(),
            "enquiries": lead.enquiries.order_by("-created_at", "-pk")[:30]}


@register.simple_tag
def icon(name):
    from django.utils.html import format_html
    return format_html('<svg class="ico" aria-hidden="true" focusable="false"><use href="#i-{}"/></svg>', name)

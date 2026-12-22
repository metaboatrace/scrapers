from datetime import date

from metaboatrace.scrapers.official.website.v1707 import BASE_URL
from metaboatrace.scrapers.official.website.v1707.utils import format_date_for_query_string


def create_event_holding_page_url(date: date) -> str:
    return f"{BASE_URL}/owpc/pc/race/index?hd={format_date_for_query_string(date)}"

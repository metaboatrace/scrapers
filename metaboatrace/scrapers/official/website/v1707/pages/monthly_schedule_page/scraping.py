import re
from datetime import date, timedelta
from typing import IO

from bs4 import BeautifulSoup
from metaboatrace.models.stadium import Event, SeriesGrade, SeriesKind, StadiumTelCode

from metaboatrace.scrapers.official.website.exceptions import ScrapingError
from metaboatrace.scrapers.official.website.v1707.decorators import no_content_handleable
from metaboatrace.scrapers.official.website.v1707.utils import (
    get_attribute_or_raise,
    get_optional_attribute,
    select_one_or_raise,
)


@no_content_handleable
# 命名について（extract を採用した理由）
# scrape_events にしようと思ったが scrape の目的語はスクレイピング対象のWebページだから違和感ある
# get_events はアクセサメソッド見たいなニュアンスがあって違和感ある
# 引数のWebページのHTMLからデータを抜き出すという意味で extract が合ってると思ったので以下の名前にした
def extract_events(file: IO[str]) -> list[Event]:
    soup = BeautifulSoup(file, "html.parser")

    schedule_rows = soup.select("table.is-spritedNone1 tbody tr")
    if len(schedule_rows) != 24:
        # 公式サイトの仕様では場を指定できるが、用途がまだないのでYAGNI原則を遵守して未実装
        raise ScrapingError

    _, current_month = _parse_calendar(soup)
    offset_day = _parse_offset_date(soup)

    data = []

    for stadium_tel_code, row in enumerate(schedule_rows, 1):
        date_pointer = offset_day

        for series_cell in row.select("td"):
            series_days_str = get_optional_attribute(series_cell, "colspan")
            if series_days_str is None:
                date_pointer = date_pointer + timedelta(1)
                continue

            series_days = int(series_days_str)
            title = series_cell.get_text()

            if title and (date_pointer.month == current_month):
                data.append(
                    Event(
                        stadium_tel_code=StadiumTelCode(stadium_tel_code),
                        starts_on=date_pointer,
                        days=series_days,
                        grade=_parse_race_grade_from_html_class(series_cell["class"][0])
                        or _parse_race_grade_from_event_title(title)
                        or SeriesGrade.NO_GRADE,
                        kind=_parse_race_kind_from_html_class(series_cell["class"][0])
                        or _parse_race_kind_from_event_title(title)
                        or SeriesKind.UNCATEGORIZED,
                        title=title,
                    )
                )

            date_pointer = date_pointer + timedelta(series_days)

    return data


def _next_month(year: int, month: int) -> tuple[int, int]:
    return (year + 1, 1) if month == 12 else (year, month + 1)


def _previous_month(year: int, month: int) -> tuple[int, int]:
    return (year - 1, 12) if month == 1 else (year, month - 1)


def _parse_calendar(soup: BeautifulSoup) -> tuple[int, int]:
    """どの年月の月間スケジュールかを返す

    Args:
        soup (BeautifulSoup): bs4でパースされた月間スケジュールのHTML

    Returns:
        tuple[int, int]: 西暦と月のタプル
    """
    if match := re.search(
        r"\?ym=(\d{6})",
        get_attribute_or_raise(select_one_or_raise(soup, "li.title2_navsLeft a"), "href"),
    ):
        return _next_month(year=int(match.group(1)[:4]), month=int(match.group(1)[4:]))
    raise ScrapingError


def _parse_offset_date(soup: BeautifulSoup) -> date:
    """月間スケジュールの起点となる日付を返す

    例えば、スクレイピング対象の月間スケジュールが2015年11月の場合でも、カレンダーは11/01から始まっているとは限らない
    前月の28日などから始まっている可能性があり、月により開始日はまちまちである。それを動的に取得する

    Args:
        soup (BeautifulSoup): bs4でパースされた月間スケジュールのHTML

    Returns:
        date: 月間スケジュールの起点となる日付
    """
    year, month = _parse_calendar(soup)

    if match := re.search(
        r"(\d{1,2})", select_one_or_raise(soup, "table thead tr").select("th")[1].get_text()
    ):
        start_day = int(match.group(1))
        if start_day == 1:
            return date(year, month, 1)
        year_of_last_month, last_month = _previous_month(year, month)
        return date(year_of_last_month, last_month, start_day)

    raise ScrapingError


def _parse_race_grade_from_event_title(event_title: str) -> SeriesGrade | None:
    if match := re.search(
        r"G[1-3]{1}", event_title.translate(str.maketrans("ＧⅠⅡⅢ１２３", "G123123"))
    ):
        try:
            return SeriesGrade(match.group(0))
        except ValueError:
            return None
    else:
        return None


def _parse_race_grade_from_html_class(html_class: str) -> SeriesGrade | None:
    if match := re.match(r"is-gradeColor(SG|G[123])", html_class):
        return SeriesGrade.from_string(match.group(1))

    if html_class == "is-gradeColorLady":
        return SeriesGrade.G3

    return None


def _parse_race_kind_from_event_title(event_title: str) -> SeriesKind | None:
    if re.search(r"男女[wWＷ]優勝戦", event_title):
        return SeriesKind.DOUBLE_WINNER
    return None


_HTML_CLASS_TO_SERIES_KIND: dict[str, SeriesKind] = {
    "is-gradeColorRookie": SeriesKind.ROOKIE,
    "is-gradeColorVenus": SeriesKind.VENUS,
    "is-gradeColorLady": SeriesKind.ALL_LADIES,
    "is-gradeColorTakumi": SeriesKind.SENIOR,
}


def _parse_race_kind_from_html_class(html_class: str) -> SeriesKind | None:
    return _HTML_CLASS_TO_SERIES_KIND.get(html_class)

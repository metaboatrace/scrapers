import re
from typing import IO

from bs4 import BeautifulSoup
from metaboatrace.models.stadium import EventHolding, EventHoldingStatus, StadiumTelCode

from metaboatrace.scrapers.official.website.v1707.factories import (
    CANCELED_TEXT_TO_EVENT_HOLDING_STATUS,
    EventHoldingStatusFactory,
)

CANCELED_TEXTS = list(CANCELED_TEXT_TO_EVENT_HOLDING_STATUS)

# 途中のレースからの打ち切り（「4R以降中止順延」「10R以降中止」）。N より前のレースは
# 行われているので、場ごとの中止・順延とは区別する。
PARTIAL_CANCELLATION_PATTERN = re.compile(r"(\d+)R以降中止")


def extract_event_holdings(file: IO[str]) -> list[EventHolding]:
    soup = BeautifulSoup(file, "html.parser")

    data = []
    for tbody in soup.select(".table1 table tbody"):
        # ページには「本日のレース」の .table1 とは別に、翌日開催分の
        # 「電話投票前日発売」プレビューを表示する .table1 が id="dyn-presaleTitle"
        # の見出しに続けて存在する。CSS クラスではこの2つを区別できないため、
        # 見出しより後ろの tbody (= 翌日開催分) は本日の開催状況として扱わない。
        if tbody.find_previous(id="dyn-presaleTitle") is not None:
            continue

        text = tbody.get_text()
        html_string = str(tbody)

        if day_text := _cancel_text(text):
            status = EventHoldingStatusFactory.create(day_text)
            progress_day = None
        else:
            status = EventHoldingStatus.OPEN
            progress_day = _progress_day(text)

        data.append(
            EventHolding(
                stadium_tel_code=_stadium_tel_code(html_string),
                date=None,
                status=status,
                progress_day=progress_day,
                canceled_from_race_number=_canceled_from_race_number(text),
            )
        )

    return data


def _cancel_text(text: str) -> str | None:
    if PARTIAL_CANCELLATION_PATTERN.search(text):
        return None
    for ct in CANCELED_TEXTS:
        if ct in text:
            return ct
    return None


def _canceled_from_race_number(text: str) -> int | None:
    match = PARTIAL_CANCELLATION_PATTERN.search(text)
    return int(match.group(1)) if match else None


def _stadium_tel_code(html_string: str) -> StadiumTelCode:
    match = re.search(r"\?jcd=(\d{2})", html_string)
    if not match:
        raise ValueError("Invalid file format")
    return StadiumTelCode(int(match.group(1)))


def _progress_day(text: str) -> int | None:
    match = re.search(r"(初日|[\d１２３４５６７]日目|最終日)", text)

    if not match:
        return None

    day_text = match.group(0)
    if day_text == "初日":
        return 1
    if day_text == "最終日":
        return -1
    return int(day_text[0].translate(str.maketrans("１２３４５６７", "1234567")))

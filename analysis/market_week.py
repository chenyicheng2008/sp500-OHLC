"""Is the last weekly (W-FRI) bar finished?

A weekly bar is labelled with its Friday. It is final once no trading session is left between
the last one in the data and that Friday, which also covers a Friday that is a market holiday
(2026-12-25: the week ended with the 12-24 session). NYSE full-day holidays are computed by
rule; an unscheduled closure is not known here and would only leave a bar marked unfinished.
"""
from __future__ import annotations

import pandas as pd
from pandas.tseries.holiday import (AbstractHolidayCalendar, GoodFriday, Holiday, USLaborDay, USMartinLutherKingJr,
                                    USMemorialDay, USPresidentsDay, USThanksgivingDay, nearest_workday, sunday_to_monday)
from pandas.tseries.offsets import CustomBusinessDay


class NYSE(AbstractHolidayCalendar):
    rules = [
        # a Saturday New Year's Day is not made up on the Friday before
        Holiday("New Year", month=1, day=1, observance=sunday_to_monday),
        USMartinLutherKingJr, USPresidentsDay, GoodFriday, USMemorialDay,
        Holiday("Juneteenth", month=6, day=19, start_date="2022-01-01", observance=nearest_workday),
        Holiday("Independence Day", month=7, day=4, observance=nearest_workday),
        USLaborDay, USThanksgivingDay,
        Holiday("Christmas", month=12, day=25, observance=nearest_workday),
    ]


SESSION = CustomBusinessDay(calendar=NYSE())


def next_session(last) -> pd.Timestamp:
    return pd.Timestamp(last).normalize() + SESSION


def week_done(last, label) -> bool:
    """True when the weekly bar labelled `label` (a Friday) has no session left after `last`."""
    return bool(next_session(last) > pd.Timestamp(label).normalize())

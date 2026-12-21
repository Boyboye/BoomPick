"""Shared enumerations. Values are the wire format for the frontend."""

from enum import StrEnum


class FixtureStatus(StrEnum):
    SCHEDULED = "scheduled"
    LIVE = "live"
    FINISHED = "finished"
    POSTPONED = "postponed"
    CANCELLED = "cancelled"


class AnalysisStatus(StrEnum):
    PENDING = "pending"
    ANALYSED = "analysed"
    SKIPPED = "skipped"
    FAILED = "failed"


class Market(StrEnum):
    MATCH_RESULT = "1x2"
    DOUBLE_CHANCE = "double_chance"
    OVER_1_5 = "over_1_5"
    OVER_2_5 = "over_2_5"
    OVER_3_5 = "over_3_5"
    UNDER_2_5 = "under_2_5"
    UNDER_3_5 = "under_3_5"
    DRAW_NO_BET = "draw_no_bet"
    BTTS = "btts"


class SelectionName(StrEnum):
    HOME = "home"
    DRAW = "draw"
    AWAY = "away"
    HOME_OR_DRAW = "home_or_draw"
    DRAW_OR_AWAY = "draw_or_away"
    HOME_OR_AWAY = "home_or_away"
    OVER = "over"
    UNDER = "under"
    YES = "yes"
    NO = "no"


class SelectionStatus(StrEnum):
    QUALIFIED = "qualified"
    REJECTED = "rejected"


class ResultStatus(StrEnum):
    PENDING = "pending"
    WON = "won"
    LOST = "lost"
    VOID = "void"
    POSTPONED = "postponed"
    ABANDONED = "abandoned"


class Period(StrEnum):
    DAY = "day"
    WEEK = "week"
    MONTH = "month"
    ALL = "all"

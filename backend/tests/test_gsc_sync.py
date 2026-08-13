from datetime import date, datetime, timedelta, timezone

from app.services.gsc_sync import GSC_DELAY_DAYS, _needs_sync, resolve_date_range


def test_resolve_date_range_ends_before_today_by_delay():
    for range_key, expected_days in [("7d", 7), ("28d", 28), ("3m", 90), ("6m", 180)]:
        start, end = resolve_date_range(range_key)
        assert end == date.today() - timedelta(days=GSC_DELAY_DAYS)
        assert (end - start).days == expected_days - 1


def test_resolve_date_range_rejects_unknown_key():
    try:
        resolve_date_range("1y")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_needs_sync_true_when_dates_missing():
    start, end = date(2026, 1, 1), date(2026, 1, 3)
    cached = {date(2026, 1, 1), date(2026, 1, 2)}  # missing the 3rd
    connection = {"last_synced_at": datetime.now(timezone.utc).isoformat()}
    assert _needs_sync(cached, start, end, connection) is True


def test_needs_sync_false_when_fully_cached_and_recently_synced():
    start, end = date(2026, 1, 1), date(2026, 1, 3)
    cached = {date(2026, 1, 1), date(2026, 1, 2), date(2026, 1, 3)}
    connection = {"last_synced_at": datetime.now(timezone.utc).isoformat()}
    assert _needs_sync(cached, start, end, connection) is False


def test_needs_sync_true_when_fully_cached_but_stale():
    start, end = date(2026, 1, 1), date(2026, 1, 3)
    cached = {date(2026, 1, 1), date(2026, 1, 2), date(2026, 1, 3)}
    stale_sync = datetime.now(timezone.utc) - timedelta(hours=13)
    connection = {"last_synced_at": stale_sync.isoformat()}
    assert _needs_sync(cached, start, end, connection) is True


def test_needs_sync_true_when_never_synced():
    start, end = date(2026, 1, 1), date(2026, 1, 3)
    cached = {date(2026, 1, 1), date(2026, 1, 2), date(2026, 1, 3)}
    assert _needs_sync(cached, start, end, {"last_synced_at": None}) is True

"""Print a sample daily AWS cost report.

The figures are fake. A config file lists where the report would be sent.
Later steps replace the figures with Cost Explorer data and send the text.
"""

import argparse
import json
import sys
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP


SUPPORTED_DESTINATION_TYPES = ("google_chat",)


class ConfigError(Exception):
    """The config file is missing, unreadable, or does not match the expected shape."""


@dataclass(frozen=True)
class Destination:
    destination_type: str
    name: str
    enabled: bool


@dataclass(frozen=True)
class Config:
    destinations: tuple


@dataclass(frozen=True)
class ServiceCost:
    name: str
    amount: Decimal


@dataclass(frozen=True)
class CostReport:
    latest_day: str
    previous_day: str
    services: tuple
    previous_total: Decimal
    month_start: str
    month_through: str
    month_total: Decimal
    prior_start: str
    prior_through: str
    prior_total: Decimal
    forecast_total: Decimal
    forecast_low: Decimal
    forecast_high: Decimal
    anomalies: tuple
    unit: str = "USD"


def format_money(amount, unit):
    quantized = Decimal(amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"{quantized:,.2f} {unit}"


def format_change(current, previous, unit):
    delta = Decimal(current) - Decimal(previous)
    shown = delta.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if Decimal(previous) == 0:
        return f"{shown:+,.2f} {unit} (no earlier spend to compare)"
    percent = (delta / Decimal(previous) * Decimal(100)).quantize(
        Decimal("0.1"), rounding=ROUND_HALF_UP
    )
    return f"{shown:+,.2f} {unit} ({percent:+.1f}%)"


def render(report):
    latest_total = sum((item.amount for item in report.services), Decimal("0"))
    ranked = sorted(report.services, key=lambda item: item.amount, reverse=True)
    lines = [
        "AWS cost report",
        f"Latest complete day: {report.latest_day}",
        f"Total: {format_money(latest_total, report.unit)}",
        f"Previous day: {report.previous_day}",
        f"Total: {format_money(report.previous_total, report.unit)}",
        f"Change: {format_change(latest_total, report.previous_total, report.unit)}",
        "",
        (
            f"Month to date ({report.month_start} to {report.month_through}): "
            f"{format_money(report.month_total, report.unit)}"
        ),
        (
            f"Same point last month ({report.prior_start} to {report.prior_through}): "
            f"{format_money(report.prior_total, report.unit)}"
        ),
        f"Change: {format_change(report.month_total, report.prior_total, report.unit)}",
        "",
        f"Top services on {report.latest_day}:",
    ]
    for index, item in enumerate(ranked, start=1):
        lines.append(f"{index}. {item.name} — {format_money(item.amount, report.unit)}")
    lines.extend(
        [
            "",
            (
                "Month-end forecast: "
                f"{format_money(report.forecast_total, report.unit)} "
                f"(range {format_money(report.forecast_low, report.unit)} "
                f"to {format_money(report.forecast_high, report.unit)})"
            ),
            "Open anomalies:",
        ]
    )
    if report.anomalies:
        lines.extend(f"- {item}" for item in report.anomalies)
    else:
        lines.append("None")
    return "\n".join(lines)


def load_config(path):
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except FileNotFoundError as exc:
        raise ConfigError(f"Config file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ConfigError(f"Config file is not valid JSON: {path}") from exc

    if not isinstance(data, dict) or "destinations" not in data:
        raise ConfigError("Config must contain a destinations list.")
    raw_destinations = data["destinations"]
    if not isinstance(raw_destinations, list):
        raise ConfigError("destinations must be a list.")

    destinations = tuple(
        _destination_from_item(index, item)
        for index, item in enumerate(raw_destinations, start=1)
    )
    return Config(destinations=destinations)


def _destination_from_item(index, item):
    if not isinstance(item, dict):
        raise ConfigError(f"Destination {index} must be an object.")
    name = item.get("name")
    destination_type = item.get("type")
    enabled = item.get("enabled")
    if not isinstance(name, str) or name.strip() == "":
        raise ConfigError(f"Destination {index} needs a name.")
    if destination_type not in SUPPORTED_DESTINATION_TYPES:
        supported = ", ".join(SUPPORTED_DESTINATION_TYPES)
        raise ConfigError(
            f"Destination {index} has type {destination_type!r}. Supported types: {supported}."
        )
    if not isinstance(enabled, bool):
        raise ConfigError(f"Destination {index} needs enabled set to true or false.")
    return Destination(destination_type=destination_type, name=name, enabled=enabled)


def describe_destinations(config):
    enabled = [item for item in config.destinations if item.enabled]
    if not enabled:
        raise ConfigError(
            "No destination is enabled. Set enabled to true for at least one destination."
        )
    lines = ["Destinations:"]
    for item in config.destinations:
        state = "on" if item.enabled else "off"
        lines.append(f"- {item.name} ({item.destination_type}): {state}")
    return "\n".join(lines)


def sample_report():
    return CostReport(
        latest_day="2026-12-15",
        previous_day="2026-12-14",
        services=(
            ServiceCost("Amazon Simple Storage Service", Decimal("9.40")),
            ServiceCost("Amazon Elastic Compute Cloud - Compute", Decimal("18.20")),
            ServiceCost("EC2 - Other", Decimal("2.40")),
            ServiceCost("Amazon Relational Database Service", Decimal("8.15")),
            ServiceCost("AmazonCloudWatch", Decimal("4.03")),
        ),
        previous_total=Decimal("39.01"),
        month_start="2026-12-01",
        month_through="2026-12-15",
        month_total=Decimal("610.22"),
        prior_start="2026-11-01",
        prior_through="2026-11-15",
        prior_total=Decimal("580.00"),
        forecast_total=Decimal("1240.00"),
        forecast_low=Decimal("1180.00"),
        forecast_high=Decimal("1310.00"),
        anomalies=(),
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description="Print a daily AWS cost report.")
    parser.add_argument("--config", required=True, help="Path to the JSON config file")
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
        print(describe_destinations(config))
    except ConfigError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print()
    print("Sample data. Later this text will be filled from AWS and sent to the destinations above.")
    print()
    print(render(sample_report()))
    return 0


if __name__ == "__main__":
    sys.exit(main())

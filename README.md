# AWS daily cost report

A Python program that will read one AWS account's costs and post a daily report to the destinations switched on in a config file. Google Chat is the first destination type.

The report is meant to include:

- the latest complete day's total
- the change from the day before
- month-to-date spend compared with the same point last month
- the top services for that day
- a forecast for the end of the month
- open cost anomalies

## What works now

The program prints a sample report with fake numbers. It also reads a config file and prints which destinations are on or off. It does not call AWS, and it does not send the message yet.

Requires Python 3.11.

```bash
python3.11 cost_report.py --config config.example.json
```

## Config

`config.example.json` lists destinations. Copy it to `config.json` to make a local file. `config.json` is gitignored.

```json
{
  "destinations": [
    {
      "type": "google_chat",
      "name": "billing",
      "enabled": true
    }
  ]
}
```

| Field | Meaning |
| --- | --- |
| `type` | Where the report goes. `google_chat` is the only supported type. |
| `name` | A label so two destinations of the same type can be told apart. |
| `enabled` | `true` sends the report there. `false` keeps it in the list but skips it. |

At least one destination must be enabled. A missing file, invalid JSON, or an unknown `type` stops the program with an error.

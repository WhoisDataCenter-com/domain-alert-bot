# Domain Alert Bot

Slack or Teams alerts for newly registered domains that contain your keywords.

## Requirements
Python 3.8+ (standard library only) and a paid API key: https://app.whoisdatacenter.com/sign-up

## Run
```bash
export WDC_API_KEY=YOUR_API_KEY
export WEBHOOK_URL=your-incoming-webhook-url
python3 domain_alert_bot.py --keyword mybrand --dry-run
```
Remove `--dry-run` to post. Run it once a day with cron.

## API used
`GET https://api.whoisdatacenter.com/v4/download/nrd` (each day downloaded uses API credits).

## Notes
A match is a lead to investigate, not proof of abuse.

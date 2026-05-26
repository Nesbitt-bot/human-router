# Token Accounting

## Estimation Formula

For MVP, use deterministic approximation:

```
estimated_tokens = ceil(char_count / 4)
```

This is labeled as "approximate" in the tokenizer_name field.

## Ledger Categories

| Category | Description |
|----------|----- -------|
| input_prompt | Sender's initial prompt |
| placeholder_output | Placeholder messages |
| human_answer_output | Final human answers |
| system_status | System status messages |
| cancellation | Cancellation notices |

## Dashboard Semantics

Sender dashboard shows:

- Estimated tokens by day
- Estimated tokens by category
- Estimated tokens per conversation
- Estimated tokens per request

## Limitations

- Tokens are estimated, not actual provider tokens
- Different models may have different tokenization
- Human answers are not tokenized by a model
- Cost calculations are estimates based on configured rates

## Configurable Rates

Set in `.env`:

```
TOKEN_INPUT_PRICE_MICROS=10
TOKEN_OUTPUT_PRICE_MICROS=20
```

Values are in micros (millionths of a currency unit).

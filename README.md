# mtg-vocab

A small thought experiment that answers the question "How much of my vocabulary is based on MTG?" (too much, undoubtedly).

1. Pull raw MTG database from scryfall: https://scryfall.com/docs/api/bulk-data/all
2. Download dictionary of real words
3. Map raw MTG DB to names
4. Chunk names into distinct words
5. Filter to only words in dictionary

## Getting Started

Install [uv](https://docs.astral.sh/uv/getting-started/installation/)

```
uv sync
uv run start
```

## Output

The results will be output to `data/mtg_vocab.csv`
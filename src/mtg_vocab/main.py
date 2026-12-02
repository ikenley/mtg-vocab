from dataclasses import dataclass
from urllib.request import urlretrieve
from pathlib import Path
from duckdb import DuckDBPyRelation
import duckdb


@dataclass(frozen=True)
class Config:
    data_dir: Path = Path(__file__).parent.parent.parent / "data"
    dictionary_url: str = (
        "https://raw.githubusercontent.com/zeisler/scrabble/refs/heads/master/db/dictionary.csv"
    )
    dictionary_path: Path = data_dir / "dictionary.csv"
    frequent_words_url: str = (
        "https://raw.githubusercontent.com/first20hours/google-10000-english/refs/heads/master/google-10000-english.txt"
    )
    frequent_words_path: Path = data_dir / "frequent_words.csv"
    output_path: Path = data_dir / "mtg_vocab.csv"


config = Config()


def main() -> None:
    print("Hello from mtg-vocab!")
    download_files()
    card_words = get_card_words()
    dictionary_words = filter_dictionary_words(card_words)
    infrequent_words = filter_infrequent_words(dictionary_words)
    write_result(infrequent_words, config.output_path)


def download_files() -> None:
    """Download the dictionary and frequent words files if they don't already exist."""
    print("Downloading files...")
    download_file(
        url=config.dictionary_url,
        dest=config.dictionary_path,
    )
    download_file(
        url=config.frequent_words_url,
        dest=config.frequent_words_path,
    )


def download_file(url: str, dest: Path) -> None:
    print(f"Downloading {url} to {dest}...")
    if dest.is_file():
        print(f"File {dest} already exists. Skipping download.")
        return
    urlretrieve(url, dest)


def get_row_count(relation: DuckDBPyRelation) -> int:
    """Get the row count of a DuckDB relation."""
    return relation.count("*").fetchall()[0][0]


def get_card_words() -> DuckDBPyRelation:
    """Get a DuckDB relation of card words."""
    card_path = config.data_dir / "oracle-cards-20261202100202.jsonl.gz"
    print(f"Reading card words from {card_path}...")
    all_words = duckdb.sql(f"""select unnest(string_split(name, ' ')) as word
            from read_json('{card_path}')""")
    sanitized_words = duckdb.sql(
        f"""select distinct lower(regexp_replace(word, '[^a-zA-Z]', '')) as word
        from all_words"""
    )
    print(f"Fetched {get_row_count(sanitized_words)} sanitized words.")
    return sanitized_words


def filter_dictionary_words(card_words: DuckDBPyRelation) -> DuckDBPyRelation:
    """Filter to dictionary words from the card words relation."""
    dictionary_path = config.dictionary_path
    print(f"Filtering to dictionary words from {dictionary_path}...")
    dictionary_words = duckdb.sql(
        f"""select word from read_csv('{dictionary_path}', names = ['word'])"""
    )
    filtered_words = duckdb.sql(f"""select cw.word
            from card_words cw
            left join dictionary_words dw on cw.word = dw.word
            where dw.word is not null""")
    print(f"Filtered to {get_row_count(filtered_words)} dictionary words.")
    return filtered_words


def filter_infrequent_words(card_words: DuckDBPyRelation) -> DuckDBPyRelation:
    """Filter out frequent words from the card words relation."""
    frequent_words_path = config.frequent_words_path
    print(f"Filtering out frequent words from {frequent_words_path}...")
    frequent_words = duckdb.sql(
        f"""select word from read_csv('{frequent_words_path}', names = ['word'])"""
    )
    filtered_words = duckdb.sql(f"""select cw.word
        from card_words cw
        left join frequent_words fw on cw.word = fw.word
        where fw.word is null""")
    print(f"Filtered to {get_row_count(filtered_words)} infrequent words.")
    return filtered_words


def write_result(result: DuckDBPyRelation, output_path: Path) -> None:
    """Write the result to a CSV file."""
    print(f"Writing result to {output_path}...")
    count = get_row_count(result)
    result.write_csv(output_path)
    print(f"{count} words written to {output_path}")
    print("Summary:")
    result.show()

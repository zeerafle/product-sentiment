import pandas as pd
import re
import string
import emoji
import nltk
from nltk.tokenize import word_tokenize
from Sastrawi.StopWordRemover.StopWordRemoverFactory import StopWordRemoverFactory
from Sastrawi.Stemmer.StemmerFactory import StemmerFactory
from pathlib import Path

def clean(jsonl_path: str, out_csv: str = "data/clean_reviews.csv"):
    """
    Minimal deterministic cleaning pipeline:
      - load JSONL
      - keep review, star
      - drop nulls, lowercase, collapse whitespace
    """
    df = pd.read_json(jsonl_path, lines=True)
    df = df[["review", "star"]].copy()
    df = df.dropna(subset=["review"])
    df["review"] = df["review"].astype(str).map(lambda s: s.lower())
    df["review"] = df["review"].str.replace(r"\s+", " ", regex=True).str.strip()
    df = df.drop_duplicates(subset=["review"])
    # remove special character
    # numbers
    df.review = df.review.map(preprocess_numbers)
    # punctuation
    df.review = df.review.map(remove_punctuation)
    # emoji
    df.review = df.review.map(preprocess_emojis)
    # repeated letters
    df.review = df.review.map(normalize_review)
    # common mistakes
    df.review = df.review.map(replace_abbreviations)
    # remove 'nya' word which detached from the word before it
    df.review = df.review.map(remove_detached_nya)
    # stopwords removal
    nltk.download('punk_tab')
    factory = StopWordRemoverFactory()
    stopwords = factory.get_stop_words()
    df.review = df.review.apply(lambda x: remove_stopwords(x, stopwords))
    # whitespaces
    df.review = df.review.map(remove_whitespaces)
    # drop any empty row (no text) after all the preprocessing
    df = df[~df["review"].str.match(r"^\s*$", na=False)]
    # stemming
    stemmer_factory = StemmerFactory()
    stemmer = stemmer_factory.create_stemmer()
    df.review = df.review.map(lambda x: stemmer.stem(x))
    Path(out_csv).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_csv, index=False)
    return out_csv


def preprocess_numbers(x):
    # Pattern 1: Price expressions - convert to [PRICE] token
    price_pattern = r"\b\d+(?:[,.]\d+)*(?:rb|ribu|k|jt|juta|m|million)\b"
    x = re.sub(price_pattern, "[PRICE]", x)

    # Pattern 2: Simple math expressions - remove these
    math_pattern = r"\b\d+[\+\-\*\/]\d+\b"
    x = re.sub(math_pattern, "", x)

    # Pattern 3: Split number prefix from words (e.g., 2hari -> 2 hari)
    word_prefix_pattern = r"(\d+)(\w+)"
    x = re.sub(word_prefix_pattern, r"\1 \2", x)

    # Pattern 4: Remove repeated words (e.g., masing2 -> masing-masing)
    repeated_word_pattern = r"(\w+)2\b"
    x = re.sub(repeated_word_pattern, r"\1-\1", x)

    # Pattern 5: Remove standalone numbers that aren't part of important expressions (time and/or quantity)
    # This should run last to avoid interfering with other patterns
    standalone_num_pattern = r"\b\d+\b(?!\s+(?:tahun|thn|bulan|bln|hari|hr|minggu|mgg|jam|jm|menit|mnt|detik|dtk|pcs|kantong|kantng|bungkus|box|paket|biji|buah))"
    x = re.sub(standalone_num_pattern, "", x)

    return x.strip()


def remove_punctuation(x):
    punctuations = set(string.punctuation)
    cleaned_text = ''.join(char for char in x if char not in punctuations)
    return cleaned_text


def preprocess_emojis(x):
    text = emoji.demojize(x, language='id', delimiters=(" ", " "))
    return text.replace('_', ' ').strip()


def normalize_repeated_letters(word):
    # Only replace if a character repeats 3 or more times
    return re.sub(r'(.)\1{2,}', r'\1', word)


def normalize_review(text):
    return ' '.join([normalize_repeated_letters(w) for w in text.split()])


def replace_abbreviations(text):
    common_abbv = {
        'yg': 'yang',
        'gak': 'tidak',
        'nggak': 'tidak',
        'gk': 'tidak',
        'ga': 'tidak',
        'tdk': 'tidak',
        'gitu': 'begitu',
        'bgt': 'banget',
        'bgtu': 'begitu',
        'lgsg': 'langsung',
        'mantab': 'mantap',
        'mntp': 'mantap',
        'moga': 'semoga',
        'gede': 'besar',
        'thx': 'terima kasih',
        'makasih': 'terima kasih',
        'terimakasih': 'terima kasih',
        'trims': 'terima kasih',
        'tp': 'tapi',
        'sy': 'saya',
        'sya': 'saya',
        'sdh': 'sudah',
        'smpai': 'sampai',
        'dgn': 'dengan',
    }

    for abbv, full in common_abbv.items():
        text = re.sub(r'\b' + abbv + r'\b', full, text)
    return text


def remove_detached_nya(text):
    return re.sub(r'(\w+)\s+nya\b', r'\1', text)


def remove_stopwords(x, stopwords):
    word_token = word_tokenize(x)
    important_words = [word for word in word_token if word.lower() not in stopwords]
    return ' '.join(important_words)


def remove_whitespaces(x):
    return re.sub(r"\s+"," ", x).strip()

import gzip
import os
from pathlib import Path
from typing import Dict

import joblib
import numpy as np
import pandas as pd
import requests
from gensim.models import KeyedVectors
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import LabelEncoder


def compute_fasttext_tfidf_features(
    clean_csv, out_dir="data/features/v1", vector_size=300
):
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(clean_csv)

    tfidf_out = compute_tfidf_features(
        df, out_dir
    )  # ensure the tfidf model is computed and saved
    tfidf_vectorizer = joblib.load(f"{tfidf_out}/tfidf_vectorizer.joblib")
    feature_names = tfidf_vectorizer.get_feature_names_out()
    word_to_tfidf = dict(zip(feature_names, tfidf_vectorizer.idf_))

    fasttext_out = get_fasttext_embeddings(
        out_dir
    )  # ensure the fasttext embeddings are downloaded and saved
    word_vectors = KeyedVectors.load(f"{fasttext_out}/cc.id.300.kvmodel")

    X = np.array(
        [
            get_document_vector_tfidf(text, vector_size, word_vectors, word_to_tfidf)
            for text in df["review"].astype(str)
        ]
    )
    le = LabelEncoder()
    y = df.star.map(star_to_label).values
    y = le.fit_transform(y)

    np.save(Path(out_dir, "X_fasttext_tfidf.npy"), X)
    np.save(Path(out_dir, "y.npy"), y)

    return out_dir


def get_document_vector_tfidf(
    text, vector_size, word_vectors: KeyedVectors, word_to_tfidf: Dict[str, float]
):
    sentence_words = text.split()

    # Get vectors and weights for each word
    word_vectors_list = []
    word_weights = []

    for word in sentence_words:
        if word in word_vectors and word in word_to_tfidf:
            word_vectors_list.append(word_vectors[word])
            word_weights.append(word_to_tfidf[word])

    if not word_vectors_list:
        return np.zeros(vector_size)

    word_vectors_array = np.array(word_vectors_list)
    word_weights = np.array(word_weights)

    # normalize weights
    word_weights = word_weights / np.sum(word_weights)

    # calculate weighted average (i.e. the fasttext vector times the tfidf weight for each word)
    weighted_average = np.zeros(vector_size)
    for i, vector in enumerate(word_vectors_array):
        weighted_average += vector * word_weights[i]

    return weighted_average


def get_fasttext_embeddings(out_dir):
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    fasttext_out = Path(out_dir) / "fasttext"
    fasttext_out.mkdir(parents=True, exist_ok=True)
    fasttext_model_path = fasttext_out / "cc.id.300.kvmodel"
    if not fasttext_model_path.exists():
        download_and_extract_gz(
            "https://dl.fbaipublicfiles.com/fasttext/vectors-crawl/cc.id.300.vec.gz",
            fasttext_out,
        )
        model = KeyedVectors.load_word2vec_format(fasttext_out / "cc.id.300.vec")
        model.save(fasttext_model_path)
    return str(fasttext_out)


def compute_tfidf_features(dataframe, out_dir="data/features/v1"):
    vectorizer = TfidfVectorizer(max_features=10_000)
    _ = vectorizer.fit_transform(dataframe["review"].astype(str))
    # Save matrix (sparse) and metadata
    joblib.dump(vectorizer, Path(out_dir) / "tfidf_vectorizer.joblib")
    return str(out_dir)


def star_to_label(x):
    if x <= 2:
        return "negative"
    elif x == 5:
        return "positive"
    else:
        return "neutral"


def download_and_extract_gz(url, output_dir="web"):
    # Create the web directory in the current working directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)

    # Get the filename from the URL
    filename = os.path.basename(url)
    output_filename = os.path.splitext(filename)[0]  # Remove .gz extension

    # Save the downloaded .gz file
    gz_path = os.path.join(output_dir, filename)
    output_path = os.path.join(output_dir, output_filename)

    # Check if the extracted file already exists
    if os.path.exists(output_path):
        print(
            f"File already exists at {output_path}. Skipping download and extraction."
        )
        return output_path

    # Download the file
    print(f"Downloading from {url}...")
    response = requests.get(url, stream=True)
    response.raise_for_status()  # Raise an exception for failed downloads

    with open(gz_path, "wb") as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)

    # Extract the .gz file
    print(f"Extracting to {output_path}...")
    with gzip.open(gz_path, "rb") as gz_file:
        with open(output_path, "wb") as output_file:
            output_file.write(gz_file.read())

    print(f"Download and extraction complete! File saved to {output_path}")
    return output_path

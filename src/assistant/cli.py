import os
import json
import time
import typer
from typing import Optional, List
from rich import print

from .config import settings
from .drive_sync import sync_drive
from .parsers import parse_file
from .chunking import split_text
from .embeddings import EmbeddingClient
from .vectorstore import VectorStore
from .rag import answer_question
from .scheduler import start_scheduler

app = typer.Typer(add_completion=False)


def _ensure_dirs():
    os.makedirs(settings.raw_dir, exist_ok=True)
    os.makedirs(settings.parsed_dir, exist_ok=True)
    os.makedirs(settings.index_dir, exist_ok=True)


@app.command()
def ingest(
    force: bool = typer.Option(False, help="Rebuild vector index from scratch (ignores current index)"),
    sample: bool = typer.Option(False, help="Ingest healthcare sample dataset from data/sample"),
    no_cache: bool = typer.Option(False, help="Ignore parsed cache and re-parse all files"),
    drive_only: bool = typer.Option(False, help="Force Google Drive sync and skip local sample data")
):
    """Sync from Google Drive and update FAISS index, or ingest sample dataset."""
    _ensure_dirs()

    parsed_paths: List[str] = []

    if drive_only and sample:
        print("[yellow]Both --drive-only and --sample set; proceeding with --drive-only.")

    if sample and not drive_only:
        sample_dir = os.path.join(os.getcwd(), "data", "sample")
        if not os.path.isdir(sample_dir):
            print(f"[red]Sample directory not found: {sample_dir}")
            raise typer.Exit(code=1)
        files = [os.path.join(sample_dir, f) for f in os.listdir(sample_dir) if os.path.isfile(os.path.join(sample_dir, f))]
        changed = files  # treat all as changed when using sample
    else:
        changed = sync_drive()
        files = [os.path.join(settings.raw_dir, f) for f in os.listdir(settings.raw_dir) if os.path.isfile(os.path.join(settings.raw_dir, f))]

    # Parse files
    for fpath in files:
        fname = os.path.basename(fpath)
        cache_path = os.path.join(settings.parsed_dir, f"{fname}.txt")
        use_cache = os.path.exists(cache_path) and (not no_cache) and (not force) and (fpath not in changed)
        if use_cache:
            parsed_paths.append(cache_path)
            continue
        try:
            text = parse_file(fpath)
        except Exception as e:
            print(f"[yellow]Skip {fpath}: {e}")
            continue
        with open(cache_path, "w", encoding="utf-8") as f:
            f.write(text)
        parsed_paths.append(cache_path)

    # Chunk and embed
    embedder = EmbeddingClient()
    texts: List[str] = []
    metas: List[dict] = []
    for p in parsed_paths:
        with open(p, "r", encoding="utf-8") as f:
            txt = f.read()
        chunks = split_text(txt, settings.chunk_size, settings.chunk_overlap)
        for i, ch in enumerate(chunks):
            texts.append(ch)
            metas.append({
                "source": os.path.basename(p).replace(".txt", ""),
                "chunk": i,
                "text": ch,
            })

    if not texts:
        print("[yellow]No texts to embed. Aborting.")
        return

    vecs = embedder.embed(texts)
    store = VectorStore(settings.index_dir)
    store.load()

    if force:
        store.index = None
        store.metadatas = []

    store.add(vecs, metas)
    store.save()
    print(f"[green]Ingestion complete. Added/updated {len(vecs)} chunks.")


@app.command()
def ask(question: str):
    store = VectorStore(settings.index_dir)
    store.load()
    result = answer_question(question, store, settings.top_k)
    print("\n[bold]Answer:[/bold]\n")
    print(result["answer"])
    print("\n[bold]Sources:[/bold]")
    for i, s in enumerate(result["sources"], 1):
        print(f"[{i}] {s['source']} (score={s['score']:.3f})")


@app.command()
def schedule(minutes: int = typer.Option(60, help="Ingestion interval in minutes")):
    start_scheduler(minutes, job_callback=lambda: ingest())


if __name__ == "__main__":
    app()

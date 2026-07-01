from corpus.chunker import Chunker
from corpus.metadata_builder import MetadataBuilder


def main() -> None:
    documents_path, review_path = MetadataBuilder().run()
    chunks_path = Chunker(documents_path=str(documents_path)).run()

    print("Corpus artifacts created")
    print(f"Documents : {documents_path}")
    print(f"Review    : {review_path}")
    print(f"Chunks    : {chunks_path}")


if __name__ == "__main__":
    main()

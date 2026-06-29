from dataclasses import dataclass

@dataclass
class KnowledgeAsset:
    title: str
    url: str
    hierarchy: list[str]
    asset_type: str

    downloaded: bool = False
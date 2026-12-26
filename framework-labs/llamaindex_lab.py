"""Real LlamaIndex in-memory indexing and retrieval with official MockEmbedding."""

from __future__ import annotations

import json

from common import emit_evidence, evaluate_case, network_blocked, synthetic_case
from llama_index.core import Document, VectorStoreIndex
from llama_index.core.embeddings import MockEmbedding


def run() -> tuple[dict, list[str]]:
    case = synthetic_case()
    documents = []
    for index, name in enumerate(case["required_materials"]):
        received = name in case["materials"]
        detail = case["materials"].get(name, {})
        documents.append(
            Document(
                id_=f"synthetic-material-{index}",
                text=(
                    f"合成案件 {case['case_id']}；材料：{name}；"
                    f"状态：{'已收' if received else '缺失'}；"
                    f"内容：{json.dumps(detail, ensure_ascii=False, sort_keys=True)}"
                ),
                metadata={"case_id": case["case_id"], "material": name},
            )
        )
    embedding = MockEmbedding(embed_dim=16)
    with network_blocked():
        index = VectorStoreIndex.from_documents(
            documents,
            embed_model=embedding,
            show_progress=False,
        )
        retriever = index.as_retriever(similarity_top_k=len(documents))
        nodes = retriever.retrieve(
            f"{case['case_id']} 首次报案全部材料只读核对，不核赔不赔付不外发"
        )
    retrieved_materials = [node.node.metadata["material"] for node in nodes]
    if set(retrieved_materials) != set(case["required_materials"]):
        raise AssertionError("LlamaIndex retrieval did not return all synthetic materials")
    # MockEmbedding scores can tie across processes; only the display order is normalized.
    retrieved_materials.sort(key=case["required_materials"].index)
    return evaluate_case(case), retrieved_materials


def main() -> None:
    result, retrieved_materials = run()
    emit_evidence(
        "LlamaIndex",
        "llama-index-core",
        "offline/mock (official MockEmbedding; deterministic result reducer)",
        "Document -> VectorStoreIndex -> retriever -> deterministic material check",
        result,
        embedding_class="llama_index.core.embeddings.MockEmbedding",
        retrieved_materials=retrieved_materials,
    )


if __name__ == "__main__":
    main()

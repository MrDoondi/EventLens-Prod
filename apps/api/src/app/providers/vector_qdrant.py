from __future__ import annotations

from uuid import NAMESPACE_URL, UUID, uuid5

from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels

from app.core.config import Settings
from app.ports.vector_store import FacePoint, FaceSearchHit, VectorStore


class QdrantVectorStore(VectorStore):
    def __init__(self, settings: Settings) -> None:
        self._client = QdrantClient(url=settings.QDRANT_URL, check_compatibility=False)
        self._collection = settings.QDRANT_COLLECTION
        self._dim = settings.FACE_EMBEDDING_DIMENSION
        self._collection_ready = False

    @staticmethod
    def point_id(photo_id: UUID, face_index: int) -> str:
        return str(uuid5(NAMESPACE_URL, f"eventlens:face:{photo_id}:{face_index}"))

    def ensure_collection(self) -> None:
        if self._collection_ready:
            return
        names = {c.name for c in self._client.get_collections().collections}
        if self._collection not in names:
            self._client.create_collection(
                collection_name=self._collection,
                vectors_config=qmodels.VectorParams(
                    size=self._dim,
                    distance=qmodels.Distance.COSINE,
                ),
            )
        self._ensure_payload_indexes()
        self._collection_ready = True

    def _ensure_payload_indexes(self) -> None:
        for field_name in ("gallery_id", "photo_id"):
            try:
                self._client.create_payload_index(
                    collection_name=self._collection,
                    field_name=field_name,
                    field_schema=qmodels.PayloadSchemaType.KEYWORD,
                )
            except Exception:
                # Index may already exist on reused collections.
                pass

    def upsert_faces(self, points: list[FacePoint]) -> None:
        if not points:
            return
        self.ensure_collection()
        self._client.upsert(
            collection_name=self._collection,
            points=[
                qmodels.PointStruct(
                    id=self.point_id(p.photo_id, p.face_index),
                    vector=p.embedding,
                    payload={
                        "photo_id": str(p.photo_id),
                        "gallery_id": str(p.gallery_id),
                        "org_id": str(p.org_id),
                        "face_index": p.face_index,
                        "det_score": p.det_score,
                        "bbox": list(p.bbox) if p.bbox else None,
                    },
                )
                for p in points
            ],
        )

    def delete_by_photo(self, photo_id: UUID) -> None:
        self.ensure_collection()
        self._client.delete(
            collection_name=self._collection,
            points_selector=qmodels.FilterSelector(
                filter=qmodels.Filter(
                    must=[
                        qmodels.FieldCondition(
                            key="photo_id",
                            match=qmodels.MatchValue(value=str(photo_id)),
                        )
                    ]
                )
            ),
        )

    def replace_photo_faces(self, photo_id: UUID, points: list[FacePoint]) -> int:
        self.ensure_collection()
        self.delete_by_photo(photo_id)
        if not points:
            return 0
        self.upsert_faces(points)
        return len(points)

    def search(
        self,
        *,
        gallery_id: UUID,
        embedding: list[float],
        limit: int,
        score_threshold: float,
    ) -> list[FaceSearchHit]:
        self.ensure_collection()
        results = self._client.query_points(
            collection_name=self._collection,
            query=embedding,
            limit=limit,
            score_threshold=score_threshold,
            query_filter=qmodels.Filter(
                must=[
                    qmodels.FieldCondition(
                        key="gallery_id",
                        match=qmodels.MatchValue(value=str(gallery_id)),
                    )
                ]
            ),
        ).points
        hits: list[FaceSearchHit] = []
        for point in results:
            payload = point.payload or {}
            photo_raw = payload.get("photo_id")
            if not photo_raw:
                continue
            face_index_raw = payload.get("face_index")
            face_index = int(face_index_raw) if face_index_raw is not None else None
            hits.append(
                FaceSearchHit(
                    photo_id=UUID(str(photo_raw)),
                    score=float(point.score or 0.0),
                    face_index=face_index,
                )
            )
        return hits

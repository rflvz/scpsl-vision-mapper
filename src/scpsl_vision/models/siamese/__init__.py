"""Phase 5 (CONDITIONAL) — siamese contingency net (DNT-489).

Only built if Phase 4 (DNT-488) concludes the domain gap is too large. Learns
visual similarity from auto-generated pairs (same RoomType = positive, different
= negative), robust to lighting/occlusion with NO extra labeling.
"""

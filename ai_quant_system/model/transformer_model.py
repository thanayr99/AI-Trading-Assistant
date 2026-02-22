"""Transformer model for multi-stock directional prediction."""

from __future__ import annotations

from dataclasses import dataclass

import torch
import torch.nn as nn


@dataclass
class TransformerConfig:
    """Model hyperparameters."""

    price_feature_dim: int = 10
    news_feature_dim: int = 8
    hidden_dim: int = 64
    num_heads: int = 4
    num_layers: int = 2
    dropout: float = 0.1
    num_stocks: int = 512
    stock_embedding_dim: int = 16


class StockPriceTransformer(nn.Module):
    """
    Dual-input model:
    - price sequence: [batch, seq_len, price_feature_dim]
    - news vector: [batch, news_feature_dim]
    - stock ids: [batch]
    Returns sigmoid probability for upward movement.
    """

    def __init__(self, cfg: TransformerConfig) -> None:
        super().__init__()
        self.cfg = cfg

        self.price_projection = nn.Linear(cfg.price_feature_dim, cfg.hidden_dim)

        enc_layer = nn.TransformerEncoderLayer(
            d_model=cfg.hidden_dim,
            nhead=cfg.num_heads,
            dim_feedforward=cfg.hidden_dim * 4,
            dropout=cfg.dropout,
            batch_first=True,
            activation="gelu",
        )
        self.transformer = nn.TransformerEncoder(enc_layer, num_layers=cfg.num_layers)

        self.news_encoder = nn.Sequential(
            nn.Linear(cfg.news_feature_dim, cfg.hidden_dim),
            nn.GELU(),
            nn.Dropout(cfg.dropout),
            nn.Linear(cfg.hidden_dim, cfg.hidden_dim),
            nn.GELU(),
        )

        self.stock_embedding = nn.Embedding(cfg.num_stocks, cfg.stock_embedding_dim)

        self.classifier = nn.Sequential(
            nn.Linear(cfg.hidden_dim + cfg.hidden_dim + cfg.stock_embedding_dim, cfg.hidden_dim),
            nn.GELU(),
            nn.Dropout(cfg.dropout),
            nn.Linear(cfg.hidden_dim, 1),
        )

    def forward(
        self,
        price_sequence: torch.Tensor,
        news_vector: torch.Tensor,
        stock_ids: torch.Tensor,
    ) -> torch.Tensor:
        """
        Compute probability of upward move.

        Returns:
            Tensor shaped [batch] with values in [0, 1].
        """
        price_h = self.price_projection(price_sequence)
        price_h = self.transformer(price_h)
        price_repr = price_h[:, -1, :]

        news_repr = self.news_encoder(news_vector)
        stock_repr = self.stock_embedding(stock_ids)

        merged = torch.cat([price_repr, news_repr, stock_repr], dim=-1)
        logits = self.classifier(merged).squeeze(-1)
        return torch.sigmoid(logits)

    @torch.no_grad()
    def predict_proba(
        self,
        price_sequence: torch.Tensor,
        news_vector: torch.Tensor,
        stock_ids: torch.Tensor,
    ) -> torch.Tensor:
        """Inference helper."""
        self.eval()
        return self.forward(price_sequence, news_vector, stock_ids)


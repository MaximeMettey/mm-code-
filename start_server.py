#!/usr/bin/env python3
"""
Script de démarrage du serveur d'autocomplétion.
"""

import sys
import argparse
from pathlib import Path

# Ajouter le répertoire racine au PYTHONPATH
sys.path.insert(0, str(Path(__file__).parent))

import uvicorn
from loguru import logger


def main():
    """Point d'entrée principal."""
    parser = argparse.ArgumentParser(
        description="Serveur d'autocomplétion de code LLM"
    )
    parser.add_argument(
        "--host",
        type=str,
        default="0.0.0.0",
        help="Adresse d'écoute (défaut: 0.0.0.0)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Port d'écoute (défaut: 8000)",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=1,
        help="Nombre de workers (défaut: 1)",
    )
    parser.add_argument(
        "--reload",
        action="store_true",
        help="Activer le rechargement automatique (dev)",
    )
    parser.add_argument(
        "--log-level",
        type=str,
        default="info",
        choices=["debug", "info", "warning", "error"],
        help="Niveau de log (défaut: info)",
    )

    args = parser.parse_args()

    logger.info("=" * 60)
    logger.info("Code LLM - Serveur d'autocomplétion")
    logger.info("=" * 60)
    logger.info(f"Host: {args.host}:{args.port}")
    logger.info(f"Workers: {args.workers}")
    logger.info(f"Log level: {args.log_level}")
    logger.info("=" * 60)

    # Démarrer le serveur
    uvicorn.run(
        "src.inference.server:app",
        host=args.host,
        port=args.port,
        workers=args.workers,
        reload=args.reload,
        log_level=args.log_level,
    )


if __name__ == "__main__":
    main()

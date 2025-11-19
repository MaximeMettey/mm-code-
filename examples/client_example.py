#!/usr/bin/env python3
"""
Exemple d'utilisation du client pour l'API d'autocomplétion.
"""

import httpx
import asyncio
from typing import List, Dict, Any
import time


class CodeCompletionClient:
    """Client pour l'API d'autocomplétion."""

    def __init__(self, base_url: str = "http://localhost:8000"):
        """
        Initialise le client.

        Args:
            base_url: URL de base de l'API
        """
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=30.0)

    async def complete(
        self,
        prompt: str,
        language: str = "python",
        max_new_tokens: int = 64,
        temperature: float = 0.2,
        num_completions: int = 3,
    ) -> Dict[str, Any]:
        """
        Demande des complétions de code.

        Args:
            prompt: Code à compléter
            language: Langage de programmation
            max_new_tokens: Nombre max de tokens
            temperature: Température de génération
            num_completions: Nombre de complétions

        Returns:
            Réponse de l'API
        """
        response = await self.client.post(
            f"{self.base_url}/v1/completions",
            json={
                "prompt": prompt,
                "language": language,
                "max_new_tokens": max_new_tokens,
                "temperature": temperature,
                "num_completions": num_completions,
            },
        )
        response.raise_for_status()
        return response.json()

    async def health(self) -> Dict[str, Any]:
        """Vérifie la santé du service."""
        response = await self.client.get(f"{self.base_url}/v1/health")
        response.raise_for_status()
        return response.json()

    async def stats(self) -> Dict[str, Any]:
        """Récupère les statistiques."""
        response = await self.client.get(f"{self.base_url}/v1/stats")
        response.raise_for_status()
        return response.json()

    async def close(self):
        """Ferme le client."""
        await self.client.aclose()


async def main():
    """Exemple d'utilisation."""
    client = CodeCompletionClient()

    print("=" * 60)
    print("Code LLM - Exemple de client")
    print("=" * 60)

    # 1. Vérifier la santé
    print("\n1. Vérification de santé...")
    health = await client.health()
    print(f"   Status: {health['status']}")
    print(f"   Modèle: {health['model_info']['model_name']}")
    print(f"   Uptime: {health['uptime']:.2f}s")

    # 2. Exemple de complétion simple
    print("\n2. Complétion simple...")
    prompt1 = "def calculate_fibonacci(n):"
    result1 = await client.complete(prompt1, num_completions=3)

    print(f"   Prompt: {prompt1}")
    print(f"   Temps: {result1['inference_time']:.3f}s")
    print(f"   Caché: {result1['cached']}")
    print(f"   Nombre de complétions: {len(result1['completions'])}")
    print("\n   Complétions:")
    for i, completion in enumerate(result1['completions'], 1):
        print(f"   [{i}] {completion[:100]}...")

    # 3. Complétion avec contexte
    print("\n3. Complétion avec contexte...")
    prompt2 = """class DataProcessor:
    def __init__(self, data):
        self.data = data

    def process(self):"""

    result2 = await client.complete(prompt2, max_new_tokens=128)
    print(f"   Temps: {result2['inference_time']:.3f}s")
    print(f"   Caché: {result2['cached']}")
    print(f"\n   Meilleure complétion:\n{result2['completions'][0]}")

    # 4. Test de cache (refaire la même requête)
    print("\n4. Test de cache (requête identique)...")
    start = time.time()
    result3 = await client.complete(prompt1, num_completions=3)
    cache_time = time.time() - start

    print(f"   Temps: {result3['inference_time']:.3f}s")
    print(f"   Caché: {result3['cached']}")
    print(f"   Speedup: {result1['inference_time'] / cache_time:.2f}x")

    # 5. Statistiques finales
    print("\n5. Statistiques...")
    stats = await client.stats()
    print(f"   Requêtes totales: {stats['model']['total_requests']}")
    print(f"   Hit rate cache: {stats['cache']['hit_rate']:.2%}")
    if 'avg_inference_time' in stats['model']:
        print(f"   Temps moyen: {stats['model']['avg_inference_time']:.3f}s")

    print("\n" + "=" * 60)

    await client.close()


if __name__ == "__main__":
    asyncio.run(main())

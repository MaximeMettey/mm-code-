"""
Moteur d'autocomplétion intelligent avec ranking et filtrage.
"""

from typing import List, Dict, Any, Optional
import re
from dataclasses import dataclass
from loguru import logger


@dataclass
class CompletionCandidate:
    """Candidat de complétion avec score."""
    text: str
    score: float
    metadata: Dict[str, Any]


class AutocompleteEngine:
    """Moteur d'autocomplétion avec ranking intelligent."""

    def __init__(self):
        """Initialise le moteur d'autocomplétion."""
        self.stats = {
            "total_completions": 0,
            "filtered_completions": 0,
        }

    def rank_completions(
        self,
        completions: List[str],
        context: str,
        language: str = "python",
    ) -> List[CompletionCandidate]:
        """
        Classe et filtre les complétions selon plusieurs critères.

        Args:
            completions: Liste de complétions brutes
            context: Contexte du code (ligne actuelle + précédentes)
            language: Langage de programmation

        Returns:
            Liste de candidats classés par score
        """
        candidates = []

        for completion in completions:
            score = self._calculate_score(completion, context, language)

            if score > 0:  # Filtrer les complétions invalides
                candidates.append(
                    CompletionCandidate(
                        text=completion,
                        score=score,
                        metadata={
                            "length": len(completion),
                            "lines": completion.count("\n") + 1,
                        }
                    )
                )

        # Trier par score décroissant
        candidates.sort(key=lambda x: x.score, reverse=True)

        self.stats["total_completions"] += len(completions)
        self.stats["filtered_completions"] += len(candidates)

        logger.debug(
            f"Ranking: {len(completions)} complétions → "
            f"{len(candidates)} candidates"
        )

        return candidates

    def _calculate_score(
        self,
        completion: str,
        context: str,
        language: str,
    ) -> float:
        """
        Calcule un score de qualité pour une complétion.

        Critères:
        - Longueur raisonnable
        - Indentation cohérente
        - Syntaxe valide (basique)
        - Pertinence au contexte

        Returns:
            Score entre 0 et 1
        """
        score = 1.0

        # 1. Longueur
        if len(completion) == 0:
            return 0.0
        elif len(completion) > 500:
            score *= 0.5  # Pénaliser les complétions trop longues

        # 2. Vérifier si non vide et non juste des espaces
        if not completion.strip():
            return 0.0

        # 3. Indentation cohérente (Python)
        if language == "python":
            # Détecter l'indentation du contexte
            context_indent = self._get_indentation(context)
            completion_indent = self._get_indentation(completion)

            # Bonus si indentation cohérente
            if context_indent == completion_indent:
                score *= 1.2
            elif abs(context_indent - completion_indent) > 8:
                score *= 0.7  # Pénaliser indentation très différente

        # 4. Syntaxe basique (pas de caractères bizarres)
        if language == "python":
            # Vérifier quelques erreurs de syntaxe évidentes
            if completion.count("(") != completion.count(")"):
                score *= 0.8
            if completion.count("[") != completion.count("]"):
                score *= 0.8
            if completion.count("{") != completion.count("}"):
                score *= 0.8

        # 5. Pertinence: contient des mots-clés du contexte
        context_tokens = set(re.findall(r'\b\w+\b', context.lower()))
        completion_tokens = set(re.findall(r'\b\w+\b', completion.lower()))

        common_tokens = context_tokens & completion_tokens
        if context_tokens:
            relevance = len(common_tokens) / len(context_tokens)
            score *= (0.7 + 0.3 * relevance)  # Boost si pertinent

        # 6. Éviter les répétitions
        if completion in context:
            score *= 0.3  # Forte pénalité pour duplication

        # 7. Bonus pour code structuré (fonctions, classes)
        if language == "python":
            if re.search(r'\bdef\s+\w+\(', completion):
                score *= 1.1
            if re.search(r'\bclass\s+\w+', completion):
                score *= 1.1

        return min(score, 1.0)  # Cap à 1.0

    def _get_indentation(self, text: str) -> int:
        """
        Calcule le niveau d'indentation moyen d'un texte.

        Returns:
            Nombre d'espaces d'indentation
        """
        lines = text.split("\n")
        indents = []

        for line in lines:
            if line.strip():  # Ignorer lignes vides
                # Compter les espaces au début
                spaces = len(line) - len(line.lstrip())
                indents.append(spaces)

        return sum(indents) // len(indents) if indents else 0

    def post_process(
        self,
        completion: str,
        max_lines: Optional[int] = None,
        strip_incomplete: bool = True,
    ) -> str:
        """
        Post-traite une complétion.

        Args:
            completion: Texte de complétion
            max_lines: Nombre max de lignes à retourner
            strip_incomplete: Enlever les lignes incomplètes à la fin

        Returns:
            Complétion nettoyée
        """
        # Limiter le nombre de lignes
        if max_lines:
            lines = completion.split("\n")
            completion = "\n".join(lines[:max_lines])

        # Enlever la dernière ligne si incomplète
        if strip_incomplete:
            lines = completion.split("\n")
            if len(lines) > 1 and lines[-1].strip() and not lines[-1].rstrip().endswith((":", ",", ")")):
                # Vérifier si la dernière ligne semble incomplète
                last_line = lines[-1].strip()
                if not any(last_line.endswith(c) for c in [":", ")", "]", "}", ",", ".", ";"]):
                    # Ligne potentiellement incomplète
                    completion = "\n".join(lines[:-1])

        return completion.rstrip()

    def get_stats(self) -> Dict[str, Any]:
        """Retourne les statistiques."""
        stats = self.stats.copy()
        if stats["total_completions"] > 0:
            stats["filter_rate"] = (
                stats["filtered_completions"] / stats["total_completions"]
            )
        return stats

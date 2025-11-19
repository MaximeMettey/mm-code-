"""
Tests pour le moteur d'autocomplétion.
"""

import pytest
from src.inference.autocomplete_engine import AutocompleteEngine


def test_rank_completions():
    """Test du ranking de complétions."""
    engine = AutocompleteEngine()

    completions = [
        "\n    return x + y",
        "",  # Vide, devrait être filtré
        "\n    if x > 0:\n        return x",
    ]

    context = "def add(x, y):"

    candidates = engine.rank_completions(completions, context, "python")

    # Les complétions vides devraient être filtrées
    assert len(candidates) <= len(completions)
    assert all(c.text.strip() for c in candidates)

    # Les candidats devraient être triés par score
    scores = [c.score for c in candidates]
    assert scores == sorted(scores, reverse=True)


def test_post_process():
    """Test du post-traitement."""
    engine = AutocompleteEngine()

    # Test de limitation de lignes
    completion = "line1\nline2\nline3\nline4"
    result = engine.post_process(completion, max_lines=2)
    assert result.count("\n") <= 1

    # Test de nettoyage
    completion = "    code here    "
    result = engine.post_process(completion)
    assert not result.endswith(" ")


def test_calculate_score():
    """Test du calcul de score."""
    engine = AutocompleteEngine()

    # Complétion vide devrait avoir score 0
    assert engine._calculate_score("", "context", "python") == 0.0

    # Complétion non vide devrait avoir score > 0
    score = engine._calculate_score(
        "\n    return x + y",
        "def add(x, y):",
        "python"
    )
    assert score > 0.0


def test_indentation():
    """Test de détection d'indentation."""
    engine = AutocompleteEngine()

    # Pas d'indentation
    assert engine._get_indentation("code") == 0

    # Indentation de 4 espaces
    assert engine._get_indentation("    code") == 4

    # Indentation moyenne
    text = "    line1\n        line2\n    line3"
    indent = engine._get_indentation(text)
    assert indent > 0

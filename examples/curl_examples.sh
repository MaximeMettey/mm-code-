#!/bin/bash
# Exemples d'utilisation de l'API avec curl

BASE_URL="http://localhost:8000"

echo "================================"
echo "Code LLM - Exemples cURL"
echo "================================"

# 1. Vérifier la santé
echo -e "\n1. Health check:"
curl -s "$BASE_URL/v1/health" | jq

# 2. Complétion simple
echo -e "\n2. Complétion simple:"
curl -s -X POST "$BASE_URL/v1/completions" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "def factorial(n):",
    "language": "python",
    "max_new_tokens": 64,
    "temperature": 0.2,
    "num_completions": 3
  }' | jq

# 3. Statistiques
echo -e "\n3. Statistiques:"
curl -s "$BASE_URL/v1/stats" | jq

# 4. Documentation interactive
echo -e "\n4. Documentation interactive disponible à:"
echo "   $BASE_URL/docs"

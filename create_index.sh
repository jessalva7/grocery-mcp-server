#!/bin/bash

# Create Elasticsearch index with mapping
curl -X PUT "localhost:9200/grocery_products" \
  -H "Content-Type: application/json" \
  -d @elasticsearch_mapping.json

echo "Index 'grocery_products' created with mapping"

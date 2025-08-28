#!/usr/bin/env python3

import pandas as pd
import json
from elasticsearch import Elasticsearch
from pathlib import Path
import numpy as np
from datetime import datetime
import re
import redis
from rediscluster import RedisCluster

def setup_redis_client():
    """Setup Redis client connection"""
    try:
        # Connect to single Redis instance
        rc = redis.Redis(
            host='localhost', 
            port=7001, 
            decode_responses=True, 
            socket_timeout=5,
            socket_connect_timeout=5
        )
        # Test the connection
        rc.ping()
        print("Redis client connected successfully")
        return rc
    except Exception as e:
        print(f"Redis cluster connection failed: {e}")
        
        # Fallback to single Redis instance
        try:
            print("Trying fallback to single Redis instance...")
            rc = redis.Redis(host='localhost', port=7001, decode_responses=True, socket_timeout=5)
            rc.ping()
            print("Connected to Redis single instance on port 7001")
            return rc
        except Exception as e2:
            print(f"Single Redis instance connection failed: {e2}")
            print("Continuing without Redis - category IDs will not be generated")
            return None

def get_or_create_category_id(redis_client, category_name):
    """Get existing category ID or create new one"""
    if not redis_client or not category_name:
        return None
    
    # Trim whitespace
    category_name = category_name.strip()
    if not category_name:
        return None
    
    # Check if category exists with timeout
    try:
        category_id = redis_client.get(f"category:{category_name}")
    except Exception as e:
        print(f"Redis get operation failed: {e}")
        return None
    
    if category_id:
        return int(category_id)
    
    # Create new category ID
    try:
        # Get next available ID
        next_id = redis_client.incr("category:next_id")
        
        # Store bidirectional mapping
        redis_client.set(f"category:{category_name}", next_id)
        redis_client.set(f"category_id:{next_id}", category_name)
        
        print(f"Created new category: {category_name} -> {next_id}")
        return next_id
    except Exception as e:
        print(f"Error creating category {category_name}: {e}")
        return None

def clean_price(price_str):
    """Clean price string and convert to float"""
    if pd.isna(price_str) or price_str == '':
        return None
    # Remove currency symbols and convert to float
    cleaned = re.sub(r'[^\d.]', '', str(price_str))
    try:
        return float(cleaned) if cleaned else None
    except ValueError:
        return None

def detect_file_format(df):
    """Detect if file is 2023 or 2025 format"""
    columns = df.columns.tolist()
    if 'Name' in columns and 'Current Price' in columns:
        return '2023'
    elif 'productId' in columns and 'title' in columns:
        return '2025'
    else:
        return 'unknown'

def transform_2023_format(df, redis_client):
    """Transform 2023 format to unified schema"""
    transformed = []
    for _, row in df.iterrows():
        product_id = str(row.get('Product ID', ''))
        if not product_id:  # Skip rows without productId
            continue
            
        category = row.get('Category', '')
        category_id = get_or_create_category_id(redis_client, category) if category else None
            
        doc = {
            'name': row.get('Name', ''),
            'brand': None,
            'description': None,
            'category': category,
            'categoryId': category_id,
            'currentPrice': clean_price(row.get('Current Price')),
            'previousPrice': clean_price(row.get('Previous Price')),
            'pricePerUnit': row.get('Price Per Each', ''),
            'productUrl': row.get('Product URL', ''),
            'amount': row.get('Amount', ''),
            'units': row.get('Units', ''),
            'indexedAt': datetime.now().isoformat()
        }
        # Add computed fields
        if doc['currentPrice'] and doc['previousPrice']:
            doc['hasDiscount'] = doc['currentPrice'] < doc['previousPrice']
            if doc['hasDiscount']:
                doc['discountPercentage'] = ((doc['previousPrice'] - doc['currentPrice']) / doc['previousPrice']) * 100
        
        transformed.append((product_id, doc))
    return transformed

def transform_2025_format(df, redis_client):
    """Transform 2025 format to unified schema"""
    transformed = []
    for _, row in df.iterrows():
        product_id = str(row.get('productId', ''))
        if not product_id:  # Skip rows without productId
            continue
            
        category = row.get('category', '')
        category_id = get_or_create_category_id(redis_client, category) if category else None
            
        doc = {
            'name': row.get('title', ''),
            'brand': row.get('brand', ''),
            'description': row.get('description', ''),
            'category': category,
            'categoryId': category_id,
            'currentPrice': clean_price(row.get('pricing.price')),
            'previousPrice': clean_price(row.get('pricing.wasPrice')),
            'displayPrice': row.get('pricing.displayPrice', ''),
            'memberOnlyPrice': clean_price(row.get('pricing.memberOnlyPrice')),
            'productUrl': row.get('link', ''),
            'productImage': row.get('productImage', ''),
            'packageSizing': row.get('packageSizing', ''),
            'units': row.get('uom', ''),
            'promotions': row.get('promotions', ''),
            'dealType': row.get('deal.type', ''),
            'dealText': row.get('deal.text', ''),
            'dealPrice': clean_price(row.get('deal.dealPrice')),
            'isSponsored': row.get('isSponsored', '').lower() == 'true' if row.get('isSponsored') else False,
            'inventoryStatus': row.get('inventoryIndicator.text', ''),
            'productVendor': row.get('productVendor', ''),
            'environmentalFees': clean_price(row.get('pricing.ehfTotal')),
            'indexedAt': datetime.now().isoformat()
        }
        
        # Add computed fields
        if doc['currentPrice'] and doc['previousPrice']:
            doc['hasDiscount'] = doc['currentPrice'] < doc['previousPrice']
            if doc['hasDiscount']:
                doc['discountPercentage'] = ((doc['previousPrice'] - doc['currentPrice']) / doc['previousPrice']) * 100
        
        # Price range categorization
        if doc['currentPrice']:
            if doc['currentPrice'] < 5:
                doc['priceRange'] = 'budget'
            elif doc['currentPrice'] < 20:
                doc['priceRange'] = 'mid'
            else:
                doc['priceRange'] = 'premium'
        
        transformed.append((product_id, doc))
    return transformed

def generate_dummy_embeddings(text, dims):
    """Generate dummy embeddings for demonstration"""
    if not text or pd.isna(text):
        return np.zeros(dims).tolist()
    # Simple hash-based embedding for demo
    np.random.seed(hash(str(text)) % 2**32)
    return np.random.normal(0, 1, dims).tolist()

def main():
    # Initialize Elasticsearch client with API compatibility mode
    es = Elasticsearch("http://localhost:9200")
    
    # Setup Redis client
    redis_client = setup_redis_client()
    
    # Check if Elasticsearch is running
    try:
        # Test connection with cluster health check
        es_info = es.info()
        print(f"Elasticsearch connected successfully. Info: {es_info}")
    except Exception as e:
        print(f"Error: Cannot connect to Elasticsearch: {e}")
        print("Please ensure Elasticsearch is running with 'docker-compose up -d'")
        return
    
    dataset_path = Path('dataset')
    csv_files = list(dataset_path.glob('*.csv'))
    
    if not csv_files:
        print("No CSV files found in dataset directory")
        return
    
    print(f"Found {len(csv_files)} CSV files")
    
    total_docs = 0
    
    for csv_file in csv_files:
        print(f"Processing {csv_file.name}...")
        
        try:
            df = pd.read_csv(csv_file)
            file_format = detect_file_format(df)
            
            if file_format == '2023':
                documents = transform_2023_format(df, redis_client)
            elif file_format == '2025':
                documents = transform_2025_format(df, redis_client)
            else:
                print(f"Unknown format for {csv_file.name}, skipping...")
                continue
            
            # Add embeddings to documents
            for product_id, doc in documents:
                if doc.get('name'):
                    doc['name_embedding'] = generate_dummy_embeddings(doc['name'], 128)
                if doc.get('brand'):
                    doc['brand_embedding'] = generate_dummy_embeddings(doc['brand'], 128)
                if doc.get('description'):
                    doc['description_embedding'] = generate_dummy_embeddings(doc['description'], 1024)
            
            # Bulk index documents with routing
            actions = []
            for product_id, doc in documents:
                action = {
                    "_index": "grocery_products",
                    "_id": product_id,
                    "_source": doc
                }
                if doc.get('categoryId'):
                    action["_routing"] = doc['categoryId']
                actions.append(action)
            
            if actions:
                from elasticsearch.helpers import bulk
                success, failed = bulk(es, actions, chunk_size=100)
                total_docs += success
                print(f"Indexed {success} documents from {csv_file.name}")
                if failed:
                    print(f"Failed to index {len(failed)} documents")
        
        except Exception as e:
            print(f"Error processing {csv_file.name}: {e}")
    
    print(f"\nTotal documents indexed: {total_docs}")
    
    # Print index stats
    stats = es.indices.stats(index='grocery_products')
    doc_count = stats['indices']['grocery_products']['total']['docs']['count']
    print(f"Index now contains {doc_count} documents")

if __name__ == "__main__":
    main()

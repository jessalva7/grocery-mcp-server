# Grocery MCP Server

## Setup

### Dataset Setup

1. Create the dataset directory:
```bash
mkdir dataset
```

2. Download the grocery dataset from Kaggle:
```bash
kaggle datasets download -d maximsakhan/rc-superstore-grocery-data -p dataset/
```

3. Extract the dataset:
```bash
unzip dataset/rc-superstore-grocery-data.zip -d dataset/
```

The dataset contains monthly grocery data files:
- grocery_data_jan_2025.csv
- grocery_data_feb_2025.csv
- grocery_data_mar_2025.csv
- grocery_data_apr_2025.csv
- grocery_data_may_2025.csv
- grocery_data_jun_2025.csv
- grocery_data_jul_2025.csv
- grocery_data_aug_2025.csv
- grocery_data_sep_2023.csv
- grocery_data_sep_2023_clean.csv

### Elasticsearch Setup

4. Start Elasticsearch using Docker Compose:
```bash
docker-compose up -d
```

5. Verify Elasticsearch is running:
```bash
curl http://localhost:9200
```

6. To stop Elasticsearch:
```bash
docker-compose down
```

7. Create the Elasticsearch index with mapping:
```bash
./create_index.sh
```

8. Install Python dependencies:
```bash
pip install -r requirements.txt
```

9. Populate Redis cluster with category mappings:
```bash
python populate_categories.py
```

10. Ingest data into Elasticsearch:
```bash
python ingest_data.py
```

The Docker Compose configuration includes:
- Elasticsearch 8.19.2 (ARM64 version)
- Single-node setup for development
- Security disabled for simplicity
- Data persistence with named volume
- Health checks for service monitoring
- Redis Cluster (3 nodes) for category key-value storage
- Automatic cluster initialization

## Data Schema

The dataset contains files with different schemas:

### Schema Types
- **2023 Format**: Simple schema with 7-9 columns (Name, Current Price, Previous Price, etc.)
- **2025 Format**: Complex e-commerce schema with 54-66 columns (productId, brand, pricing details, etc.)

### Unified Schema
A unified schema (`unified_schema.json`) has been created to normalize data across all file formats. Key mappings include:

| Unified Field | 2025 Format | 2023 Format |
|---------------|-------------|-------------|
| productId | productId | Product ID |
| name | title | Name |
| currentPrice | pricing.price | Current Price |
| previousPrice | pricing.wasPrice | Previous Price |
| category | - | Category |
| productUrl | link | Product URL |

See `unified_schema.json` for complete field mappings and transformation rules.

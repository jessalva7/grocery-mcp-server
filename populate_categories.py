#!/usr/bin/env python3

import redis
from rediscluster import RedisCluster
import json
import time

def populate_categories():
    """Populate Redis cluster with category name -> categoryId mappings"""
    
    # Wait for cluster to be ready
    time.sleep(15)
    
    # Redis cluster connection
    startup_nodes = [
        {"host": "localhost", "port": "7001"},
        {"host": "localhost", "port": "7002"},
        {"host": "localhost", "port": "7003"}
    ]
    
    try:
        rc = RedisCluster(startup_nodes=startup_nodes, decode_responses=True, skip_full_coverage_check=True)
        
        # Category mappings (category_name -> int16 categoryId)
        categories = {
            "Chips & Snacks": 1,
            "Canned & Pickled": 2,
            "Condiments & Sauces": 3,
            "Candy & Chocolate": 4,
            "Spices & Seasonings": 5,
            "Baking Essentials": 6,
            "Crackers & Cookies": 7,
            "Pasta & Pasta Sauce": 8,
            "Ice Cream & Desserts": 9,
            "Juice": 10,
            "Snacks": 11,
            "Frozen Meat & Seafood": 12,
            "Deli Meat": 13,
            "Yogurt": 14,
            "Coffee": 15,
            "Meals, Entrees & Sides": 16,
            "Deli Cheese": 17,
            "Easy Meals & Sides": 18,
            "Snacks, Cookies & Crackers": 19,
            "Fresh Vegetables": 20,
            "Cereal & Breakfast": 21,
            "Tea & Hot Drinks": 22,
            "Bulk Nuts and Candy": 23,
            "International Foods": 24,
            "Cheese": 25,
            "Chicken & Turkey": 26,
            "Beverages": 27,
            "Rice": 28,
            "Soft Drinks": 29,
            "Water": 30,
            "Bacon, Sausages & Hot Dogs": 31,
            "Frozen Fruit & Vegetables": 32,
            "Honey, Syrups & Spreads": 33,
            "Milk & Cream": 34,
            "Baking": 35,
            "Noodles & Noodle Soup": 36,
            "Oils & Vinegar": 37,
            "Easy Prep Meals & Sides": 38,
            "Cakes & Desserts": 39,
            "Cereal & Granola": 40,
            "Beef": 41,
            "Sports & Energy": 42,
            "Drink Mixes": 43,
            "Fresh Fruits": 44,
            "Bread": 45,
            "Bakery & Breakfast": 46,
            "Packaged Salad & Dressing": 47,
            "Frozen Pizza": 48,
            "Pork": 49,
            "Bagels, Buns & Rolls": 50,
            "Non-Dairy Milk Alternatives": 51,
            "Dips, Spreads & Antipasto": 52,
            "Dried Beans, Vegetables & Grains": 53,
            "Crackers & Condiments": 54,
            "Breakfast": 55,
            "Vegan & Vegetarian": 56,
            "Fish": 57,
            "Appetizers & Snacks": 58,
            "Condiments, Sauces & Oil": 59,
            "Chocolate, Candy & Gum": 60,
            "Butter & Spreads": 61,
            "Fresh Pasta & Sauce": 62,
            "Meat": 63,
            "Spreads & Syrups": 64,
            "Rice, Lentils, & Beans": 65,
            "Salads & Soups": 66,
            "Non-Alcoholic Drinks": 67,
            "Salmon": 68,
            "Shellfish": 69,
            "Shrimp": 70,
            "Rice & Grain": 71,
            "Non-dairy Milk Alternatives": 72,
            "Lactose Free": 73,
            "Canned, Pickled Food & Olives": 74,
            "Dried Fruits & Nuts": 75,
            "Wraps, Pitas & Flatbread": 76,
            "Egg & Egg Substitutes": 77,
            "Latin American Foods": 78,
            "Fresh Cut Fruits & Vegetables": 79,
            "Fresh Juice & Smoothies": 80,
            "Kebabs & Marinated Meat": 81,
            "Sour Cream & Dips": 82,
            "Herbs": 83,
            "Desserts & Doughs": 84,
            "Entrees & Appetizers": 85,
            "Oil & Vinegar": 86,
            "Seafood Appetizers": 87,
            "Canned": 88,
            "Lamb & Veal": 89,
            "Sushi": 90,
            "Canned Food": 91,
            "Offals, Game Meat & Fowl": 92,
            "Party Trays": 93,
            "Sandwiches": 94,
            "Beverages & Ice": 95,
            "Condiments & Salsa": 96,
            "Smoked Fish": 97,
            "Lunch & Snack Kits": 98,
            "Bakery": 99,
            "Frozen": 100,
            "Fruits & Vegetables": 101
        }
        
        # Store categories in Redis cluster
        for category_name, category_id in categories.items():
            rc.set(f"category:{category_name}", category_id)
            print(f"Stored: {category_name} -> {category_id}")
        
        # Create reverse mapping (categoryId -> category_name)
        for category_name, category_id in categories.items():
            rc.set(f"category_id:{category_id}", category_name)
        
        print(f"\nSuccessfully populated {len(categories)} categories in Redis cluster")
        
        # Test retrieval
        test_category = "Fresh Vegetables"
        category_id = rc.get(f"category:{test_category}")
        print(f"\nTest retrieval: '{test_category}' -> {category_id}")
        
    except Exception as e:
        print(f"Error connecting to Redis cluster: {e}")
        print("Make sure Redis cluster is running with: docker-compose up -d")

if __name__ == "__main__":
    populate_categories()

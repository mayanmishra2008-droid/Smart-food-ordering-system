"""Idempotent startup database creation and Haldwani seed data."""

import json
import logging
from typing import Dict, List

from sqlalchemy.orm import Session

from backend.auth import hash_password
from backend.config import get_settings
from backend.data.haldwani_graph import build_haldwani_graph
from backend.database import Base, engine
from backend.models import (
    Category,
    Delivery,
    FoodItem,
    Order,
    OrderItem,
    Payment,
    Restaurant,
    User,
)

logger = logging.getLogger("smartbite.seed")

CATEGORIES_DATA: List[Dict] = [
    {
        "name": "Kumaoni",
        "slug": "kumaoni",
        "description": "Authentic Uttarakhand Pahadi dishes & traditional thalis",
        "icon_name": "mountain",
        "display_order": 1,
    },
    {
        "name": "North Indian",
        "slug": "north-indian",
        "description": "Slow-simmered curries, tandoori breads & royal biryanis",
        "icon_name": "flame",
        "display_order": 2,
    },
    {
        "name": "Chinese",
        "slug": "chinese",
        "description": "Wok-tossed noodles, steamed momos & crispy starters",
        "icon_name": "soup",
        "display_order": 3,
    },
    {
        "name": "Pizza & Burgers",
        "slug": "pizza-burgers",
        "description": "Wood-fired artisan pizzas & double-stacked smash burgers",
        "icon_name": "pizza",
        "display_order": 4,
    },
    {
        "name": "Desserts",
        "slug": "desserts",
        "description": "Warm brownies, traditional mithai & decadent sweets",
        "icon_name": "cake",
        "display_order": 5,
    },
    {
        "name": "Beverages",
        "slug": "beverages",
        "description": "Cold brews, Pahadi masala chai & fresh fruit shakes",
        "icon_name": "coffee",
        "display_order": 6,
    },
    {
        "name": "Snacks",
        "slug": "snacks",
        "description": "Crispy street bites, chaat & evening munchies",
        "icon_name": "cookie",
        "display_order": 7,
    },
    {
        "name": "Healthy",
        "slug": "healthy",
        "description": "High-protein grain bowls, fresh greens & millet meals",
        "icon_name": "salad",
        "display_order": 8,
    },
]

RESTAURANTS_DATA: List[Dict] = [
    {
        "name": "Kumaon Darbar",
        "cuisine": "Kumaoni, North Indian",
        "description": "Heritage Pahadi kitchen serving stone-ground Kumaoni specialties & thalis.",
        "address": "Near Tikonia Crossing, Nainital Road, Haldwani",
        "phone": "+91 5946 221045",
        "rating": 4.8,
        "prep_time_min": 22,
        "graph_node_id": "R1",
        "latitude": 29.2271,
        "longitude": 79.5309,
        "image_url": "/assets/images/kumaoni-thali.png",
    },
    {
        "name": "Pahadi Rasoi & Thali House",
        "cuisine": "Kumaoni, Snacks",
        "description": "Homestyle Uttarakhand flavors crafted with organic hill lentils and ghee.",
        "address": "Mukhani Main Market, Kaladhungi Road, Haldwani",
        "phone": "+91 5946 254110",
        "rating": 4.7,
        "prep_time_min": 20,
        "graph_node_id": "R2",
        "latitude": 29.2183,
        "longitude": 79.5130,
        "image_url": "/assets/images/gahat-dal.png",
    },
    {
        "name": "Tikonia Tandoor & Biryani",
        "cuisine": "North Indian",
        "description": "Charcoal-grilled tikkas, dum biryani & velvety makhani gravies.",
        "address": "Shop 14, Tikonia Commercial Complex, Haldwani",
        "phone": "+91 5946 228901",
        "rating": 4.8,
        "prep_time_min": 25,
        "graph_node_id": "R1",
        "latitude": 29.2266,
        "longitude": 79.5301,
        "image_url": "/assets/images/hyderabadi-biryani.png",
    },
    {
        "name": "Naini Wok & Momos",
        "cuisine": "Chinese, Snacks",
        "description": "Himalayan-style steamed momos, thukpa & fiery Indo-Chinese woks.",
        "address": "Heera Nagar Lane 2, Haldwani",
        "phone": "+91 5946 241820",
        "rating": 4.6,
        "prep_time_min": 16,
        "graph_node_id": "R3",
        "latitude": 29.2139,
        "longitude": 79.5190,
        "image_url": "/assets/images/veg-momos.png",
    },
    {
        "name": "Haldwani Crust & Co.",
        "cuisine": "Pizza & Burgers",
        "description": "48-hour fermented sourdough pizzas & molten mozzarella pies.",
        "address": "Opp. Mukhani Chowk, Haldwani",
        "phone": "+91 5946 259302",
        "rating": 4.7,
        "prep_time_min": 22,
        "graph_node_id": "R2",
        "latitude": 29.2189,
        "longitude": 79.5122,
        "image_url": "/assets/images/margherita-pizza.png",
    },
    {
        "name": "Bhotia Burger Hub",
        "cuisine": "Pizza & Burgers, Snacks",
        "description": "Crispy double-patty smash burgers, peri-peri fries & loaded wraps.",
        "address": "Bhotia Parao Road, Near Tikonia, Haldwani",
        "phone": "+91 5946 223412",
        "rating": 4.6,
        "prep_time_min": 15,
        "graph_node_id": "R1",
        "latitude": 29.2258,
        "longitude": 79.5240,
        "image_url": "/assets/images/crispy-smash-burger.png",
    },
    {
        "name": "Kathgodam Hillside Cafe",
        "cuisine": "Beverages, Desserts",
        "description": "Scenic foothills cafe serving cold brews, waffles & artisan cakes.",
        "address": "Ranibagh Road, Near Railway Station, Kathgodam",
        "phone": "+91 5946 266789",
        "rating": 4.8,
        "prep_time_min": 14,
        "graph_node_id": "R4",
        "latitude": 29.2680,
        "longitude": 79.5450,
        "image_url": "/assets/images/chocolate-lava-cake.png",
    },
    {
        "name": "Heera Sweets & Desserts",
        "cuisine": "Desserts, Snacks",
        "description": "Famous for Bal Mithai, Singori, hot gulab jamun & samosa platters.",
        "address": "Heera Nagar Main Road, Haldwani",
        "phone": "+91 5946 244510",
        "rating": 4.9,
        "prep_time_min": 12,
        "graph_node_id": "R3",
        "latitude": 29.2145,
        "longitude": 79.5198,
        "image_url": "/assets/images/bal-mithai.png",
    },
    {
        "name": "Mukhani Brew Bar",
        "cuisine": "Beverages, Healthy",
        "description": "Specialty coffee, protein smoothies & cold-pressed hill juices.",
        "address": "Kaladhungi Road, Mukhani, Haldwani",
        "phone": "+91 5946 250088",
        "rating": 4.5,
        "prep_time_min": 10,
        "graph_node_id": "R2",
        "latitude": 29.2179,
        "longitude": 79.5118,
        "image_url": "/assets/images/iced-cold-brew.png",
    },
    {
        "name": "Rampur Road Spice Kitchen",
        "cuisine": "North Indian, Chinese",
        "description": "Family dining favorite serving hearty curries, rolls & Hakka combos.",
        "address": "Transport Nagar, Rampur Road, Haldwani",
        "phone": "+91 5946 234912",
        "rating": 4.5,
        "prep_time_min": 20,
        "graph_node_id": "R5",
        "latitude": 29.2035,
        "longitude": 79.5110,
        "image_url": "/assets/images/butter-chicken-naan.png",
    },
    {
        "name": "Green Bowl Haldwani",
        "cuisine": "Healthy, Beverages",
        "description": "Calorie-counted quinoa bowls, grilled paneer salads & detox coolers.",
        "address": "Civil Lines Square, Heera Nagar, Haldwani",
        "phone": "+91 5946 248777",
        "rating": 4.7,
        "prep_time_min": 14,
        "graph_node_id": "R3",
        "latitude": 29.2162,
        "longitude": 79.5215,
        "image_url": "/assets/images/quinoa-bowl.png",
    },
    {
        "name": "Doab Valley Chaap & Grill",
        "cuisine": "North Indian, Snacks",
        "description": "Smoky malai soya chaap, Amritsari kulcha & tandoori platters.",
        "address": "Rampur Road Junction, Haldwani",
        "phone": "+91 5946 239800",
        "rating": 4.4,
        "prep_time_min": 18,
        "graph_node_id": "R5",
        "latitude": 29.2048,
        "longitude": 79.5125,
        "image_url": "/assets/images/malai-soya-chaap.png",
    },
]

# 40 realistic Haldwani dishes across 8 categories and 12 restaurants
FOOD_ITEMS_DATA: List[Dict] = [
    # --- Kumaoni (5) ---
    {
        "restaurant": "Kumaon Darbar",
        "category": "Kumaoni",
        "name": "Bhatt Ki Churkani & Rice",
        "description": "Roasted black soybean curry tempered with Pahadi jakhiya served with steamed rice.",
        "price": 219.0,
        "is_veg": True,
        "rating": 4.9,
        "prep_time_min": 20,
        "is_bestseller": True,
        "image_url": "/assets/images/bhatt-churkani-custom.png",
    },
    {
        "restaurant": "Kumaon Darbar",
        "category": "Kumaoni",
        "name": "Kumaoni Royal Thali",
        "description": "Bhatt churkani, kafuli, aloo ke gutke, madua roti, cucumber raita & sweet singori.",
        "price": 349.0,
        "is_veg": True,
        "rating": 4.9,
        "prep_time_min": 25,
        "is_bestseller": True,
        "image_url": "/assets/images/kumaoni-thali.png",
    },
    {
        "restaurant": "Kumaon Darbar",
        "category": "Kumaoni",
        "name": "Pahadi Mutton Curry",
        "description": "Slow-cooked hill-style mutton simmered with whole spices, garlic & coriander.",
        "price": 429.0,
        "is_veg": False,
        "rating": 4.8,
        "prep_time_min": 30,
        "is_bestseller": False,
        "image_url": "/assets/images/pahadi-mutton.png",
    },
    {
        "restaurant": "Pahadi Rasoi & Thali House",
        "category": "Kumaoni",
        "name": "Kafuli & Madua Roti Combo",
        "description": "Iron-rich spinach & fenugreek Pahadi gravy paired with 2 finger-millet rotis.",
        "price": 199.0,
        "is_veg": True,
        "rating": 4.7,
        "prep_time_min": 18,
        "is_bestseller": False,
        "image_url": "/assets/images/kafuli-roti.png",
    },
    {
        "restaurant": "Pahadi Rasoi & Thali House",
        "category": "Kumaoni",
        "name": "Gahat Dal & Bhaang Chutney",
        "description": "Warm horse-gram lentil soup from the hills served with tangy roasted hempseed chutney.",
        "price": 179.0,
        "is_veg": True,
        "rating": 4.6,
        "prep_time_min": 18,
        "is_bestseller": False,
        "image_url": "/assets/images/gahat-dal.png",
    },
    # --- North Indian (6) ---
    {
        "restaurant": "Tikonia Tandoor & Biryani",
        "category": "North Indian",
        "name": "Royal Hyderabadi Chicken Biryani",
        "description": "Fragrant aged basmati rice layered with saffron, mint & spiced tender chicken.",
        "price": 329.0,
        "is_veg": False,
        "rating": 4.8,
        "prep_time_min": 25,
        "is_bestseller": True,
        "image_url": "/assets/images/hyderabadi-biryani.png",
    },
    {
        "restaurant": "Tikonia Tandoor & Biryani",
        "category": "North Indian",
        "name": "Paneer Tikka Makhani Bowl",
        "description": "Char-grilled cottage cheese cubes simmered in velvety tomato-cashew butter gravy.",
        "price": 289.0,
        "is_veg": True,
        "rating": 4.8,
        "prep_time_min": 20,
        "is_bestseller": True,
        "image_url": "/assets/images/paneer-makhani.png",
    },
    {
        "restaurant": "Tikonia Tandoor & Biryani",
        "category": "North Indian",
        "name": "Old Delhi Butter Chicken & Naan",
        "description": "Tandoori pulled chicken in creamy spiced makhani sauce with 2 garlic butter naans.",
        "price": 359.0,
        "is_veg": False,
        "rating": 4.9,
        "prep_time_min": 25,
        "is_bestseller": False,
        "image_url": "/assets/images/butter-chicken-naan.png",
    },
    {
        "restaurant": "Rampur Road Spice Kitchen",
        "category": "North Indian",
        "name": "Dal Makhani & Jeera Rice",
        "description": "24-hour slow-simmered black lentils finished with white butter and cumin basmati rice.",
        "price": 239.0,
        "is_veg": True,
        "rating": 4.6,
        "prep_time_min": 18,
        "is_bestseller": False,
        "image_url": "/assets/images/dal-makhani-rice.png",
    },
    {
        "restaurant": "Doab Valley Chaap & Grill",
        "category": "North Indian",
        "name": "Amritsari Kulcha & Chole",
        "description": "Crisp stuffed tandoori kulcha served with spiced Punjabi chole & pickled onions.",
        "price": 189.0,
        "is_veg": True,
        "rating": 4.5,
        "prep_time_min": 18,
        "is_bestseller": False,
        "image_url": "/assets/images/amritsari-kulcha.png",
    },
    {
        "restaurant": "Doab Valley Chaap & Grill",
        "category": "North Indian",
        "name": "Afghani Malai Soya Chaap",
        "description": "Creamy cashew-marinated soya chaap roasted over charcoal with mint dip.",
        "price": 229.0,
        "is_veg": True,
        "rating": 4.6,
        "prep_time_min": 18,
        "is_bestseller": False,
        "image_url": "/assets/images/malai-soya-chaap.png",
    },
    # --- Chinese (5) ---
    {
        "restaurant": "Naini Wok & Momos",
        "category": "Chinese",
        "name": "Steamed Himalayan Veg Momos",
        "description": "8 hand-folded dumplings stuffed with spiced cabbage, paneer & served with fiery red chutney.",
        "price": 149.0,
        "is_veg": True,
        "rating": 4.8,
        "prep_time_min": 14,
        "is_bestseller": True,
        "image_url": "/assets/images/veg-momos.png",
    },
    {
        "restaurant": "Naini Wok & Momos",
        "category": "Chinese",
        "name": "Kurkure Chicken Momos",
        "description": "Crunchy panko-crusted chicken dumplings served with garlic mayo & chili sauce.",
        "price": 189.0,
        "is_veg": False,
        "rating": 4.7,
        "prep_time_min": 16,
        "is_bestseller": False,
        "image_url": "/assets/images/kurkure-momos.png",
    },
    {
        "restaurant": "Naini Wok & Momos",
        "category": "Chinese",
        "name": "Schezwan Hakka Noodles",
        "description": "Wok-tossed noodles with crisp bell peppers, spring onions & house Schezwan chili oil.",
        "price": 199.0,
        "is_veg": True,
        "rating": 4.6,
        "prep_time_min": 15,
        "is_bestseller": False,
        "image_url": "/assets/images/hakka-noodles.png",
    },
    {
        "restaurant": "Rampur Road Spice Kitchen",
        "category": "Chinese",
        "name": "Kung Pao Chicken Wok",
        "description": "Tender diced chicken glazed in smoky soy-chili sauce with roasted peanuts & scallions.",
        "price": 279.0,
        "is_veg": False,
        "rating": 4.7,
        "prep_time_min": 20,
        "is_bestseller": False,
        "image_url": "/assets/images/kung-pao-chicken.png",
    },
    {
        "restaurant": "Rampur Road Spice Kitchen",
        "category": "Chinese",
        "name": "Chilli Paneer Dry & Fried Rice",
        "description": "Crispy cottage cheese tossed in garlic-soy sauce paired with vegetable fried rice.",
        "price": 249.0,
        "is_veg": True,
        "rating": 4.5,
        "prep_time_min": 18,
        "is_bestseller": False,
        "image_url": "/assets/images/chilli-paneer-rice.png",
    },
    # --- Pizza & Burgers (6) ---
    {
        "restaurant": "Haldwani Crust & Co.",
        "category": "Pizza & Burgers",
        "name": "Margherita Burrata Pizza",
        "description": "Wood-fired sourdough base with San Marzano sauce, creamy mozzarella & fresh basil.",
        "price": 349.0,
        "is_veg": True,
        "rating": 4.8,
        "prep_time_min": 22,
        "is_bestseller": True,
        "image_url": "/assets/images/margherita-pizza.png",
    },
    {
        "restaurant": "Haldwani Crust & Co.",
        "category": "Pizza & Burgers",
        "name": "Farmhouse Pesto Veg Pizza",
        "description": "Roasted bell peppers, caramelized onions, olives, sweet corn & basil pesto drizzle.",
        "price": 379.0,
        "is_veg": True,
        "rating": 4.7,
        "prep_time_min": 22,
        "is_bestseller": False,
        "image_url": "/assets/images/farmhouse-pizza.png",
    },
    {
        "restaurant": "Haldwani Crust & Co.",
        "category": "Pizza & Burgers",
        "name": "Smoky Peri-Peri Chicken Pizza",
        "description": "Charred peri-peri chicken chunks, jalapeños, red paprika & melted cheddar-mozzarella.",
        "price": 419.0,
        "is_veg": False,
        "rating": 4.8,
        "prep_time_min": 24,
        "is_bestseller": False,
        "image_url": "/assets/images/peri-peri-chicken-pizza.png",
    },
    {
        "restaurant": "Bhotia Burger Hub",
        "category": "Pizza & Burgers",
        "name": "Classic Crispy Smash Burger",
        "description": "Double crispy chicken patty, aged cheddar, pickled gherkins & smoky chipotle aioli.",
        "price": 229.0,
        "is_veg": False,
        "rating": 4.7,
        "prep_time_min": 15,
        "is_bestseller": True,
        "image_url": "/assets/images/crispy-smash-burger.png",
    },
    {
        "restaurant": "Bhotia Burger Hub",
        "category": "Pizza & Burgers",
        "name": "Pahadi Herb Paneer Burger",
        "description": "Crispy herb-crusted paneer steak with mint mayo, lettuce & melted cheese slice.",
        "price": 189.0,
        "is_veg": True,
        "rating": 4.6,
        "prep_time_min": 14,
        "is_bestseller": False,
        "image_url": "/assets/images/paneer-burger.png",
    },
    {
        "restaurant": "Bhotia Burger Hub",
        "category": "Pizza & Burgers",
        "name": "Double Cheese Aloo Crunch Burger",
        "description": "Golden spiced potato patty with double cheddar melt & caramelized onions.",
        "price": 139.0,
        "is_veg": True,
        "rating": 4.5,
        "prep_time_min": 12,
        "is_bestseller": False,
        "image_url": "/assets/images/aloo-burger.png",
    },
    # --- Desserts (5) ---
    {
        "restaurant": "Kathgodam Hillside Cafe",
        "category": "Desserts",
        "name": "Belgian Dark Chocolate Lava Cake",
        "description": "Warm flourless chocolate cake with molten 70% dark ganache center & vanilla bean scoop.",
        "price": 189.0,
        "is_veg": True,
        "rating": 4.9,
        "prep_time_min": 12,
        "is_bestseller": True,
        "image_url": "/assets/images/chocolate-lava-cake.png",
    },
    {
        "restaurant": "Kathgodam Hillside Cafe",
        "category": "Desserts",
        "name": "Salted Caramel Glazed Donuts (Box of 2)",
        "description": "Fluffy brioche donuts dipped in salted butter caramel & toasted hazelnuts.",
        "price": 219.0,
        "is_veg": True,
        "rating": 4.7,
        "prep_time_min": 10,
        "is_bestseller": False,
        "image_url": "/assets/images/caramel-donuts.png",
    },
    {
        "restaurant": "Heera Sweets & Desserts",
        "category": "Desserts",
        "name": "Kumaoni Bal Mithai (250g)",
        "description": "Iconic roasted khoya fudge coated with crisp white sugar balls — pride of Kumaon.",
        "price": 195.0,
        "is_veg": True,
        "rating": 4.9,
        "prep_time_min": 8,
        "is_bestseller": False,
        "image_url": "/assets/images/bal-mithai.png",
    },
    {
        "restaurant": "Heera Sweets & Desserts",
        "category": "Desserts",
        "name": "Hot Saffron Gulab Jamun (4 pcs)",
        "description": "Melt-in-mouth khoya dumplings soaked in warm cardamom-kesar rose syrup.",
        "price": 119.0,
        "is_veg": True,
        "rating": 4.8,
        "prep_time_min": 10,
        "is_bestseller": False,
        "image_url": "/assets/images/gulab-jamun.png",
    },
    {
        "restaurant": "Kathgodam Hillside Cafe",
        "category": "Desserts",
        "name": "Walnut Fudge Brownie",
        "description": "Rich dark cocoa brownie studded with roasted Himalayan walnuts.",
        "price": 159.0,
        "is_veg": True,
        "rating": 4.7,
        "prep_time_min": 10,
        "is_bestseller": False,
        "image_url": "/assets/images/walnut-brownie.png",
    },
    # --- Beverages (5) ---
    {
        "restaurant": "Mukhani Brew Bar",
        "category": "Beverages",
        "name": "Iced Hazelnut Cold Brew",
        "description": "18-hour slow-steeped Arabica cold brew over ice with roasted hazelnut & cream.",
        "price": 159.0,
        "is_veg": True,
        "rating": 4.8,
        "prep_time_min": 8,
        "is_bestseller": False,
        "image_url": "/assets/images/iced-cold-brew.png",
    },
    {
        "restaurant": "Kathgodam Hillside Cafe",
        "category": "Beverages",
        "name": "Pahadi Adrak Masala Chai Flask",
        "description": "Freshly brewed Assam tea infused with crushed ginger, green cardamom & tulsi (serves 2).",
        "price": 99.0,
        "is_veg": True,
        "rating": 4.8,
        "prep_time_min": 10,
        "is_bestseller": False,
        "image_url": "/assets/images/masala-chai.png",
    },
    {
        "restaurant": "Mukhani Brew Bar",
        "category": "Beverages",
        "name": "Alphonso Mango Thick Shake",
        "description": "Creamy mango milkshake blended with real Alphonso pulp & vanilla ice cream.",
        "price": 169.0,
        "is_veg": True,
        "rating": 4.6,
        "prep_time_min": 8,
        "is_bestseller": False,
        "image_url": "/assets/images/mango-shake.png",
    },
    {
        "restaurant": "Green Bowl Haldwani",
        "category": "Beverages",
        "name": "Buransh (Rhododendron) Cooler",
        "description": "Refreshing Uttarakhand hill-blossom squash with mint, lemon & sparkling fizz.",
        "price": 119.0,
        "is_veg": True,
        "rating": 4.7,
        "prep_time_min": 7,
        "is_bestseller": False,
        "image_url": "/assets/images/buransh-cooler.png",
    },
    {
        "restaurant": "Kathgodam Hillside Cafe",
        "category": "Beverages",
        "name": "Classic Belgian Chocolate Shake",
        "description": "Velvety chilled cocoa shake topped with dark chocolate shavings.",
        "price": 179.0,
        "is_veg": True,
        "rating": 4.7,
        "prep_time_min": 8,
        "is_bestseller": False,
        "image_url": "/assets/images/chocolate-shake.png",
    },
    # --- Snacks (4) ---
    {
        "restaurant": "Pahadi Rasoi & Thali House",
        "category": "Snacks",
        "name": "Pahadi Aloo Ke Gutke",
        "description": "Crisp pan-tossed baby potatoes with jakhiya seeds, red chilies & fresh coriander.",
        "price": 129.0,
        "is_veg": True,
        "rating": 4.7,
        "prep_time_min": 14,
        "is_bestseller": False,
        "image_url": "/assets/images/aloo-gutke.png",
    },
    {
        "restaurant": "Heera Sweets & Desserts",
        "category": "Snacks",
        "name": "Desi Ghee Punjabi Samosa (2 pcs)",
        "description": "Flaky golden pastry stuffed with spiced potatoes & cashews, served with tamarind chutney.",
        "price": 79.0,
        "is_veg": True,
        "rating": 4.8,
        "prep_time_min": 10,
        "is_bestseller": False,
        "image_url": "/assets/images/punjabi-samosa.png",
    },
    {
        "restaurant": "Bhotia Burger Hub",
        "category": "Snacks",
        "name": "Loaded Peri-Peri Cheese Fries",
        "description": "Crispy crinkle fries drenched in warm cheddar sauce, jalapeños & peri-peri spice.",
        "price": 149.0,
        "is_veg": True,
        "rating": 4.6,
        "prep_time_min": 12,
        "is_bestseller": False,
        "image_url": "/assets/images/peri-peri-fries.png",
    },
    {
        "restaurant": "Doab Valley Chaap & Grill",
        "category": "Snacks",
        "name": "Crispy Paneer Kathi Roll",
        "description": "Flaky lachha paratha wrapped around smoky paneer tikka, onions & mint sauce.",
        "price": 169.0,
        "is_veg": True,
        "rating": 4.5,
        "prep_time_min": 15,
        "is_bestseller": False,
        "image_url": "/assets/images/paneer-kathi-roll.png",
    },
    # --- Healthy (4) ---
    {
        "restaurant": "Green Bowl Haldwani",
        "category": "Healthy",
        "name": "Mediterranean Quinoa Power Bowl",
        "description": "Tri-color quinoa, roasted chickpeas, avocado, cherry tomatoes & lemon-tahini dressing.",
        "price": 269.0,
        "is_veg": True,
        "rating": 4.8,
        "prep_time_min": 14,
        "is_bestseller": False,
        "image_url": "/assets/images/quinoa-bowl.png",
    },
    {
        "restaurant": "Green Bowl Haldwani",
        "category": "Healthy",
        "name": "Herb Grilled Chicken Protein Salad",
        "description": "Lean char-grilled chicken breast over crisp romaine, broccoli, olives & balsamic glaze.",
        "price": 299.0,
        "is_veg": False,
        "rating": 4.8,
        "prep_time_min": 15,
        "is_bestseller": False,
        "image_url": "/assets/images/chicken-salad.png",
    },
    {
        "restaurant": "Green Bowl Haldwani",
        "category": "Healthy",
        "name": "High-Protein Tandoori Paneer Salad",
        "description": "Low-oil grilled paneer cubes with bell peppers, sprouts & roasted flaxseed dressing.",
        "price": 249.0,
        "is_veg": True,
        "rating": 4.6,
        "prep_time_min": 12,
        "is_bestseller": False,
        "image_url": "/assets/images/paneer-salad.png",
    },
    {
        "restaurant": "Mukhani Brew Bar",
        "category": "Healthy",
        "name": "Himalayan Honey & Chia Oatmeal Bowl",
        "description": "Rolled oats simmered in almond milk topped with wild hill honey, berries & seeds.",
        "price": 189.0,
        "is_veg": True,
        "rating": 4.7,
        "prep_time_min": 10,
        "is_bestseller": False,
        "image_url": "/assets/images/oatmeal-bowl.png",
    },
]


def ensure_tables_and_seed(db: Session) -> None:
    """Create missing tables and idempotently seed Haldwani data + env-configured admin."""
    Base.metadata.create_all(bind=engine)
    settings = get_settings()

    # 1. Seed Categories
    cat_map: Dict[str, Category] = {}
    existing_cats = db.query(Category).all()
    if not existing_cats:
        for cat in CATEGORIES_DATA:
            obj = Category(**cat)
            db.add(obj)
            db.flush()
            cat_map[obj.name] = obj
    else:
        for obj in existing_cats:
            cat_map[obj.name] = obj

    # 2. Seed Restaurants
    rest_map: Dict[str, Restaurant] = {}
    existing_rests = db.query(Restaurant).all()
    if not existing_rests:
        for rest in RESTAURANTS_DATA:
            obj = Restaurant(**rest)
            db.add(obj)
            db.flush()
            rest_map[obj.name] = obj
    else:
        rest_image_by_name = {r["name"]: r["image_url"] for r in RESTAURANTS_DATA}
        for obj in existing_rests:
            rest_map[obj.name] = obj
            expected_img = rest_image_by_name.get(obj.name)
            if expected_img and obj.image_url.startswith("/assets/images/") and obj.image_url != expected_img:
                obj.image_url = expected_img

    # 3. Seed Food Items (and sync dish-specific image paths on existing seeded rows)
    if db.query(FoodItem).count() == 0:
        for item in FOOD_ITEMS_DATA:
            restaurant_obj = rest_map.get(item["restaurant"])
            category_obj = cat_map.get(item["category"])
            if not restaurant_obj or not category_obj:
                continue
            db.add(
                FoodItem(
                    restaurant_id=restaurant_obj.id,
                    category_id=category_obj.id,
                    name=item["name"],
                    description=item["description"],
                    price=item["price"],
                    is_veg=item["is_veg"],
                    rating=item["rating"],
                    prep_time_min=item["prep_time_min"],
                    is_bestseller=item["is_bestseller"],
                    is_available=True,
                    image_url=item["image_url"],
                )
            )
    else:
        food_image_by_name = {f["name"]: f["image_url"] for f in FOOD_ITEMS_DATA}
        for existing_food in db.query(FoodItem).all():
            expected_img = food_image_by_name.get(existing_food.name)
            if (
                expected_img
                and existing_food.image_url.startswith("/assets/images/")
                and existing_food.image_url != expected_img
            ):
                existing_food.image_url = expected_img

    # 4. Seed Admin user strictly from environment variables (never hardcoded)
    if settings.admin_email and settings.admin_password:
        admin_user = db.query(User).filter(User.email == settings.admin_email).first()
        if not admin_user:
            db.add(
                User(
                    full_name="SmartBite Admin",
                    email=settings.admin_email,
                    phone="9999999999",
                    password_hash=hash_password(settings.admin_password),
                    role="admin",
                )
            )
        elif admin_user.role != "admin":
            admin_user.role = "admin"

    db.flush()

    # 5. Seed initial sample orders for Track Order & Queue demonstration if empty
    if db.query(Order).count() == 0:
        _seed_demo_orders(db, rest_map)

    db.commit()


def _seed_demo_orders(db: Session, rest_map: Dict[str, Restaurant]) -> None:
    """Seed two initial Haldwani demo orders so tracking & queue work out of the box."""
    graph = build_haldwani_graph()
    kumaon_darbar = rest_map.get("Kumaon Darbar")
    crust_co = rest_map.get("Haldwani Crust & Co.")
    if not kumaon_darbar or not crust_co:
        return

    bhatt_dish = (
        db.query(FoodItem)
        .filter(FoodItem.restaurant_id == kumaon_darbar.id)
        .first()
    )
    pizza_dish = (
        db.query(FoodItem)
        .filter(FoodItem.restaurant_id == crust_co.id)
        .first()
    )
    if not bhatt_dish or not pizza_dish:
        return

    demo_specs = [
        {
            "order_code": "SB-1001",
            "restaurant": kumaon_darbar,
            "dish": bhatt_dish,
            "qty": 2,
            "customer_name": "Aarav Joshi",
            "customer_phone": "+91 98370 11223",
            "zone": "C1",
            "address": "House 42, Lane 3, Kusumkhera, Haldwani",
            "status": "Out for Delivery",
            "queue_pos": None,
            "method": "simulated_online",
            "pay_status": "simulated_paid",
        },
        {
            "order_code": "SB-1002",
            "restaurant": crust_co,
            "dish": pizza_dish,
            "qty": 1,
            "customer_name": "Priya Bisht",
            "customer_phone": "+91 97580 44556",
            "zone": "C3",
            "address": "Near Durga Mandir, Bhotia Parao, Haldwani",
            "status": "Order Placed",
            "queue_pos": 1,
            "method": "cod",
            "pay_status": "pending",
        },
    ]

    for spec in demo_specs:
        unit_price = float(spec["dish"].price)
        subtotal = round(unit_price * spec["qty"], 2)
        fee = 0.0 if subtotal >= 499 else 40.0
        total = round(subtotal + fee, 2)
        route = graph.dijkstra(spec["restaurant"].graph_node_id, spec["zone"])

        order = Order(
            order_code=spec["order_code"],
            user_id=None,
            restaurant_id=spec["restaurant"].id,
            customer_name=spec["customer_name"],
            customer_phone=spec["customer_phone"],
            delivery_zone_id=spec["zone"],
            delivery_address=spec["address"],
            instructions="Ring doorbell upon arrival.",
            status=spec["status"],
            subtotal=subtotal,
            delivery_fee=fee,
            total_amount=total,
            queue_position=spec["queue_pos"],
        )
        db.add(order)
        db.flush()

        db.add(
            OrderItem(
                order_id=order.id,
                food_item_id=spec["dish"].id,
                food_name_snapshot=spec["dish"].name,
                unit_price_snapshot=unit_price,
                quantity=spec["qty"],
                line_total=subtotal,
            )
        )
        db.add(
            Payment(
                order_id=order.id,
                method=spec["method"],
                status=spec["pay_status"],
                amount=total,
                transaction_ref=f"DEMO-{spec['order_code']}" if spec["method"] == "simulated_online" else "",
            )
        )
        if route:
            db.add(
                Delivery(
                    order_id=order.id,
                    origin_node=spec["restaurant"].graph_node_id,
                    destination_node=spec["zone"],
                    route_path_json=json.dumps(
                        {
                            "path_ids": route["path_ids"],
                            "path": route["path"],
                            "segments": route["segments"],
                        }
                    ),
                    distance_km=route["total_distance_km"],
                    eta_minutes=route["eta_minutes"],
                )
            )

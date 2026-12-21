# Detailed database of activities per destination
# Includes category, cost (INR), coordinates, duration (hrs), opening hours, and hourly crowd profile.

activities = {
    "Goa": [
        {
            "name": "Baga Beach Water Sports",
            "category": "adventure",
            "cost": 1500.0,
            "coords": (15.5522, 73.7516),
            "duration": 2.5,
            "opening_hours": (9.0, 17.0),
            "crowd_by_hour": [2, 3, 4, 5, 6, 7, 8, 9, 6, 3, 1, 1], # 9 AM to 9 PM
            "description": "Jet skiing, parasailing, and banana boat rides on Goa's liveliest beach."
        },
        {
            "name": "Fort Aguada",
            "category": "history",
            "cost": 300.0,
            "coords": (15.4927, 73.7740),
            "duration": 1.5,
            "opening_hours": (9.30, 18.0),
            "crowd_by_hour": [3, 4, 6, 8, 8, 7, 6, 5, 2, 1, 1, 1],
            "description": "A well-preserved 17th-century Portuguese lighthouse and fort overlooking the sea."
        },
        {
            "name": "Martin's Corner",
            "category": "food",
            "cost": 1000.0,
            "coords": (15.3134, 73.9213),
            "duration": 2.0,
            "opening_hours": (11.0, 21.0),
            "crowd_by_hour": [1, 2, 3, 5, 7, 5, 3, 4, 7, 9, 10, 8],
            "description": "Legendary Goan restaurant famous for fresh seafood, pork vindaloo, and live music."
        },
        {
            "name": "Tito's Lane Nightclubs",
            "category": "nightlife",
            "cost": 2000.0,
            "coords": (15.5535, 73.7530),
            "duration": 3.0,
            "opening_hours": (18.0, 21.0), # represented in our 9am-9pm window, peak is evening
            "crowd_by_hour": [1, 1, 1, 1, 1, 1, 2, 3, 6, 8, 10, 10],
            "description": "Goa's famous nightlife hub with multiple bars, neon lights, and DJs playing until late."
        },
        {
            "name": "Dudhsagar Waterfalls Trek",
            "category": "nature",
            "cost": 800.0,
            "coords": (15.3179, 74.3149),
            "duration": 4.0,
            "opening_hours": (9.0, 16.0),
            "crowd_by_hour": [4, 6, 8, 9, 9, 8, 5, 3, 1, 1, 1, 1],
            "description": "Majestic four-tiered waterfall on the Mandovi River surrounded by dense green forest."
        },
        {
            "name": "Anjuna Flea Market Shopping",
            "category": "budget",
            "cost": 0.0,
            "coords": (15.5802, 73.7428),
            "duration": 2.0,
            "opening_hours": (9.0, 19.0),
            "crowd_by_hour": [2, 3, 5, 6, 7, 7, 8, 9, 8, 4, 1, 1],
            "description": "Bustling beachside market with handmade crafts, spices, clothes, and local street food."
        },
        {
            "name": "Basilica of Bom Jesus",
            "category": "history",
            "cost": 0.0,
            "coords": (15.5009, 73.9116),
            "duration": 1.0,
            "opening_hours": (9.0, 18.30),
            "crowd_by_hour": [3, 4, 5, 6, 6, 7, 6, 5, 3, 1, 1, 1],
            "description": "UNESCO World Heritage Site holding the mortal remains of St. Francis Xavier."
        },
        {
            "name": "Salim Ali Bird Sanctuary",
            "category": "nature",
            "cost": 150.0,
            "coords": (15.5126, 73.8647),
            "duration": 2.0,
            "opening_hours": (6.0, 18.0),
            "crowd_by_hour": [6, 5, 3, 2, 2, 2, 2, 3, 4, 3, 1, 1],
            "description": "Quiet mangrove habitat accessible via ferry, perfect for spotting local and migratory birds."
        },
        {
            "name": "Grande Island Scuba Diving",
            "category": "adventure",
            "cost": 2500.0,
            "coords": (15.3524, 73.7667),
            "duration": 4.5,
            "opening_hours": (8.0, 15.0),
            "crowd_by_hour": [6, 8, 9, 8, 5, 2, 1, 1, 1, 1, 1, 1],
            "description": "Boat trip to Grande Island for scuba diving in clear waters with exotic marine life."
        },
        {
            "name": "Chapora Fort Sunset",
            "category": "nature",
            "cost": 0.0,
            "coords": (15.6056, 73.7352),
            "duration": 1.5,
            "opening_hours": (9.0, 19.0),
            "crowd_by_hour": [1, 2, 2, 3, 3, 4, 6, 8, 10, 7, 2, 1],
            "description": "The famous 'Dil Chahta Hai' fort, offering panoramic river and beach views at sunset."
        }
    ],
    "Jaipur": [
        {
            "name": "Amber Palace Elephant Ride & Tour",
            "category": "history",
            "cost": 600.0,
            "coords": (26.9855, 75.8513),
            "duration": 3.0,
            "opening_hours": (8.0, 17.30),
            "crowd_by_hour": [5, 7, 9, 10, 9, 8, 7, 6, 4, 2, 1, 1],
            "description": "Hillside palace complex built with red sandstone and marble, showcasing Rajput architecture."
        },
        {
            "name": "Hawa Mahal Photography",
            "category": "history",
            "cost": 200.0,
            "coords": (26.9239, 75.8267),
            "duration": 1.0,
            "opening_hours": (9.0, 16.30),
            "crowd_by_hour": [4, 6, 8, 8, 7, 6, 5, 4, 3, 1, 1, 1],
            "description": "The iconic Palace of Winds with its pink latticed honeycomb windows."
        },
        {
            "name": "Chokhi Dhani Ethnic Dinner",
            "category": "food",
            "cost": 1100.0,
            "coords": (26.7668, 75.8361),
            "duration": 3.5,
            "opening_hours": (17.0, 21.0),
            "crowd_by_hour": [1, 1, 1, 1, 1, 1, 2, 4, 7, 9, 10, 10],
            "description": "Traditional Rajasthani mock-village with puppet shows, folk dance, and unlimited authentic food."
        },
        {
            "name": "Nahargarh Fort Trek",
            "category": "adventure",
            "cost": 150.0,
            "coords": (26.9374, 75.8156),
            "duration": 2.0,
            "opening_hours": (10.0, 21.0),
            "crowd_by_hour": [1, 2, 3, 4, 5, 5, 7, 9, 10, 8, 4, 1],
            "description": "Fort on the edge of Aravalli Hills providing breathtaking views of the entire pink city."
        },
        {
            "name": "Jal Mahal Lake View",
            "category": "nature",
            "cost": 0.0,
            "coords": (26.9535, 75.8462),
            "duration": 1.0,
            "opening_hours": (9.0, 21.0),
            "crowd_by_hour": [2, 3, 3, 4, 4, 5, 6, 8, 10, 8, 5, 2],
            "description": "Stunning palace standing in the middle of Man Sagar Lake, surrounded by green hills."
        },
        {
            "name": "Johri Bazaar Street Food",
            "category": "budget",
            "cost": 250.0,
            "coords": (26.9189, 75.8300),
            "duration": 2.0,
            "opening_hours": (10.0, 21.0),
            "crowd_by_hour": [1, 2, 4, 6, 7, 6, 7, 8, 9, 10, 8, 4],
            "description": "Bustling heritage market famous for silver jewelry, textiles, and delicious kachoris."
        },
        {
            "name": "City Palace Museum",
            "category": "history",
            "cost": 700.0,
            "coords": (26.9258, 75.8237),
            "duration": 2.0,
            "opening_hours": (9.30, 17.0),
            "crowd_by_hour": [3, 5, 7, 8, 8, 7, 6, 4, 2, 1, 1, 1],
            "description": "Royal residence of the Maharaja of Jaipur, featuring courtyards, museums, and armor collections."
        },
        {
            "name": "Galta Ji Monkey Temple",
            "category": "nature",
            "cost": 0.0,
            "coords": (26.9165, 75.8584),
            "duration": 2.0,
            "opening_hours": (9.0, 18.0),
            "crowd_by_hour": [3, 4, 5, 5, 4, 4, 5, 6, 8, 4, 1, 1],
            "description": "An ancient Hindu pilgrimage site in Jaipur featuring natural freshwater springs and monkeys."
        },
        {
            "name": "LMB (Laxmi Mishthan Bhandar)",
            "category": "food",
            "cost": 500.0,
            "coords": (26.9195, 75.8282),
            "duration": 1.0,
            "opening_hours": (9.0, 21.0),
            "crowd_by_hour": [2, 3, 5, 7, 8, 6, 5, 6, 8, 10, 9, 5],
            "description": "Iconic vegetarian sweet shop and restaurant in the walled city, famous for Ghewar and Thali."
        },
        {
            "name": "Birla Mandir",
            "category": "budget",
            "cost": 0.0,
            "coords": (26.8923, 75.8155),
            "duration": 1.0,
            "opening_hours": (8.0, 21.0),
            "crowd_by_hour": [3, 3, 4, 4, 4, 5, 6, 7, 9, 8, 5, 2],
            "description": "Modern Hindu temple built entirely of high-quality white marble, quiet and peaceful."
        }
    ],
    "Manali": [
        {
            "name": "Solang Valley Adventure Sports",
            "category": "adventure",
            "cost": 1200.0,
            "coords": (32.3164, 77.1606),
            "duration": 3.0,
            "opening_hours": (9.0, 18.0),
            "crowd_by_hour": [4, 6, 8, 9, 10, 9, 8, 6, 4, 2, 1, 1],
            "description": "A hotspot for paragliding, zorbing, quad biking, and amateur skiing in winter."
        },
        {
            "name": "Hadimba Temple Forest Walk",
            "category": "history",
            "cost": 0.0,
            "coords": (32.2452, 77.1794),
            "duration": 1.5,
            "opening_hours": (8.0, 18.0),
            "crowd_by_hour": [3, 5, 7, 8, 8, 7, 6, 5, 4, 2, 1, 1],
            "description": "Wooden temple built over a cave in 1553, surrounded by tall cedar (Deodar) forests."
        },
        {
            "name": "Old Manali Cafe Crawl",
            "category": "food",
            "cost": 700.0,
            "coords": (32.2548, 77.1812),
            "duration": 2.5,
            "opening_hours": (10.0, 21.0),
            "crowd_by_hour": [1, 2, 3, 4, 6, 5, 6, 7, 9, 10, 10, 8],
            "description": "Vibrant hippy vibe cafes with river views, wood-fired pizza, and live indie performances."
        },
        {
            "name": "Jogini Waterfalls Hike",
            "category": "nature",
            "cost": 0.0,
            "coords": (32.2687, 77.1901),
            "duration": 2.5,
            "opening_hours": (9.0, 17.0),
            "crowd_by_hour": [2, 4, 6, 7, 7, 6, 5, 3, 1, 1, 1, 1],
            "description": "Scenic short trek from Vashisht village ending in a tall waterfall cascading into a pool."
        },
        {
            "name": "Vashisht Hot Water Springs",
            "category": "budget",
            "cost": 0.0,
            "coords": (32.2655, 77.1867),
            "duration": 1.0,
            "opening_hours": (8.0, 21.0),
            "crowd_by_hour": [5, 6, 4, 3, 3, 3, 4, 5, 6, 5, 3, 2],
            "description": "Natural sulfur hot springs with therapeutic value, situated in a 4000-year-old temple complex."
        },
        {
            "name": "Mall Road Shopping & Snacks",
            "category": "budget",
            "cost": 150.0,
            "coords": (32.2416, 77.1887),
            "duration": 2.0,
            "opening_hours": (10.0, 21.0),
            "crowd_by_hour": [1, 2, 3, 4, 5, 4, 6, 8, 10, 9, 8, 4],
            "description": "Bustling town center with local handicrafts, woolens, wood carvings, and momos."
        },
        {
            "name": "Rohtang Pass Snow Tour",
            "category": "adventure",
            "cost": 2500.0,
            "coords": (32.3716, 77.2452),
            "duration": 5.0,
            "opening_hours": (6.0, 16.0),
            "crowd_by_hour": [6, 9, 10, 9, 8, 5, 2, 1, 1, 1, 1, 1],
            "description": "Spectacular high mountain pass (3978m) covered in snow, offering panoramic Himalayan vistas."
        },
        {
            "name": "Manu Temple",
            "category": "history",
            "cost": 0.0,
            "coords": (32.2570, 77.1772),
            "duration": 1.0,
            "opening_hours": (9.0, 18.0),
            "crowd_by_hour": [2, 3, 5, 6, 6, 5, 4, 3, 2, 1, 1, 1],
            "description": "A historic pagoda-style temple dedicated to Sage Manu, the mythological creator of humans."
        },
        {
            "name": "Great Himalayan National Park Trek",
            "category": "nature",
            "cost": 500.0,
            "coords": (31.7583, 77.4478),
            "duration": 4.5,
            "opening_hours": (9.0, 17.0),
            "crowd_by_hour": [2, 3, 4, 5, 5, 4, 3, 2, 1, 1, 1, 1],
            "description": "UNESCO World Heritage site with virgin pine forests, wild meadows, and rich biodiversity."
        },
        {
            "name": "Nehru Kund Scenic Spot",
            "category": "nature",
            "cost": 0.0,
            "coords": (32.2858, 77.1810),
            "duration": 1.0,
            "opening_hours": (9.0, 18.0),
            "crowd_by_hour": [2, 3, 4, 5, 5, 5, 6, 7, 8, 4, 1, 1],
            "description": "A natural cold water spring named after India's first Prime Minister, Jawahar Lal Nehru."
        }
    ],
    "Rishikesh": [
        {
            "name": "Shivpuri River Rafting",
            "category": "adventure",
            "cost": 1200.0,
            "coords": (30.1394, 78.3906),
            "duration": 3.0,
            "opening_hours": (8.0, 16.0),
            "crowd_by_hour": [5, 8, 10, 9, 8, 6, 4, 1, 1, 1, 1, 1],
            "description": "16 km of wild river rafting in the Ganges with rapids like Roller Coaster and Golf Course."
        },
        {
            "name": "Beatles Ashram Exploration",
            "category": "history",
            "cost": 150.0,
            "coords": (30.1189, 78.3267),
            "duration": 2.0,
            "opening_hours": (9.0, 16.0),
            "crowd_by_hour": [3, 4, 6, 8, 8, 7, 5, 3, 1, 1, 1, 1],
            "description": "Ruined ashram where the Beatles wrote the White Album, famous for dome structures and graffiti."
        },
        {
            "name": "Triveni Ghat Evening Aarti",
            "category": "nature",
            "cost": 0.0,
            "coords": (30.0935, 78.2974),
            "duration": 1.5,
            "opening_hours": (9.0, 20.0),
            "crowd_by_hour": [1, 2, 2, 3, 3, 4, 5, 7, 10, 8, 4, 1],
            "description": "A sacred ghat at the confluence of Ganges, Yamuna, and Saraswati, hosting sunset oil lamp ceremonies."
        },
        {
            "name": "Laxman Jhula & Ram Jhula Walk",
            "category": "budget",
            "cost": 0.0,
            "coords": (30.1306, 78.3242),
            "duration": 2.0,
            "opening_hours": (8.0, 21.0),
            "crowd_by_hour": [3, 4, 5, 6, 6, 6, 7, 8, 10, 9, 6, 3],
            "description": "Twin iconic suspension bridges over the holy Ganges, filled with sadhus, shops, and monkeys."
        },
        {
            "name": "Chotiwala Restaurant Lunch",
            "category": "food",
            "cost": 300.0,
            "coords": (30.1215, 78.3134),
            "duration": 1.5,
            "opening_hours": (10.0, 21.0),
            "crowd_by_hour": [1, 2, 4, 7, 9, 6, 4, 5, 7, 9, 10, 6],
            "description": "A legendary family-run vegetarian restaurant operating since 1958, serving North Indian Thalis."
        },
        {
            "name": "Kaudiyala Cliff Jumping",
            "category": "adventure",
            "cost": 500.0,
            "coords": (30.0769, 78.5028),
            "duration": 2.5,
            "opening_hours": (9.0, 16.0),
            "crowd_by_hour": [3, 5, 7, 8, 8, 6, 4, 1, 1, 1, 1, 1],
            "description": "High adrenaline cliff jumping into the deep waters of the Ganges under professional guidance."
        },
        {
            "name": "Neer Garh Waterfall Hike",
            "category": "nature",
            "cost": 50.0,
            "coords": (30.1378, 78.3371),
            "duration": 2.0,
            "opening_hours": (8.0, 18.0),
            "crowd_by_hour": [3, 5, 7, 8, 8, 7, 6, 5, 4, 2, 1, 1],
            "description": "A beautiful multi-tier jungle waterfall with natural pools to swim in."
        },
        {
            "name": "Parmarth Niketan Ashram Garden",
            "category": "history",
            "cost": 0.0,
            "coords": (30.1197, 78.3184),
            "duration": 1.5,
            "opening_hours": (9.0, 20.0),
            "crowd_by_hour": [2, 3, 4, 4, 4, 5, 6, 7, 9, 8, 5, 2],
            "description": "The largest ashram in Rishikesh, containing beautiful gardens, temples, and spiritual rooms."
        },
        {
            "name": "Jumpin Heights Bungee Jump",
            "category": "adventure",
            "cost": 4500.0,
            "coords": (30.0232, 78.3842),
            "duration": 3.0,
            "opening_hours": (9.0, 16.0),
            "crowd_by_hour": [4, 6, 8, 9, 9, 7, 4, 1, 1, 1, 1, 1],
            "description": "India's highest bungee jumping platform (83 meters) situated over a rocky river tributary."
        },
        {
            "name": "Patna Waterfall Trek",
            "category": "nature",
            "cost": 0.0,
            "coords": (30.1172, 78.3494),
            "duration": 2.0,
            "opening_hours": (9.0, 17.0),
            "crowd_by_hour": [2, 3, 4, 5, 5, 5, 4, 3, 1, 1, 1, 1],
            "description": "A short, scenic trek through Rajaji National Park forest ending at a quiet limestone waterfall."
        }
    ]
}

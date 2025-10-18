# With PyMongo/MongoDB, schemas are flexible and you don't have to define models.
# However, for clarity, here's how your collections are structured:

# User:
# {
#   "_id": ObjectId,
#   "username": str,
#   "email": str,
#   "password": str (hashed)
# }

# Charger:
# {
#   "_id": ObjectId,
#   "owner": ObjectId (from users collection),
#   "location": {
#       "type": "Point",
#       "coordinates": [longitude, latitude]
#   },
#   "type": str,
#   "capacity": int,
#   "available": bool,
#   "details": str
# }

# Review:
# {
#   "_id": ObjectId,
#   "charger_id": ObjectId,
#   "user_id": ObjectId,
#   "rating": int,
#   "comment": str
# }
from fastapi import FastAPI
from pydantic import BaseModel
from typing import List
from mangum import Mangum
import boto3
from boto3.dynamodb.conditions import Attr

app = FastAPI(title="Restaurant Recommendation API")
# connect to DynamoDB
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table("Restaurants")
class RecommendationRequest(BaseModel):
    location: str
    cuisine: str
    budget: int
    min_rating: float


class Restaurant(BaseModel):
    name: str
    rating: float
    price_level: int
    location: str


# Recommendation

class RecommendationService:
    # Applies filtering and scoring logic
    def get_recommendations(self, request: RecommendationRequest):

        response = table.scan(
            FilterExpression=
                Attr("location").eq(request.location) &
                Attr("cuisine").eq(request.cuisine) &
                Attr("rating").gte(request.min_rating) &
                Attr("price_level").lte(request.budget)
        )

        items = response.get("Items", [])


        for r in items:
            r["score"] = (r["rating"] * 0.7) + (1 / r["price_level"] * 0.3)

        sorted_items = sorted(items, key=lambda x: x["score"], reverse=True)

        return sorted_items[:5]


# API Endpoints
@app.post("/recommend")
def recommend(request: RecommendationRequest):
    engine = RecommendationService()
    results = engine.filter_and_score(request)
    return {"recommended_restaurants": results}


@app.get("/")
def health_check():
    return {"status": "API is running"}


# Lambda handler
handler = Mangum(app)
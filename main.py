from fastapi import FastAPI
from pydantic import BaseModel
from typing import List
from mangum import Mangum
import boto3
from boto3.dynamodb.conditions import Attr
from decimal import Decimal, InvalidOperation


app = FastAPI(title="Restaurant Recommendation API")
# connect to DynamoDB
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table("Restaurants")
class RecommendationRequest(BaseModel):
    location: str
    cuisine: str
    budget: int
    min_rating: float

# Recommendation

class RecommendationService:
    # Filtering and scoring logic is applied
    def get_recommendations(self, request: RecommendationRequest):

        # Convert to Decimal for DynamoDB serializer
        try:
            min_rating = Decimal(str(request.min_rating))
        except (InvalidOperation, TypeError):
            min_rating = Decimal("0")

        # budget should be integer
        try:
            budget = int(request.budget)
        except (TypeError, ValueError):
            budget = 0
        response = table.scan(
            FilterExpression=
                Attr("location").eq(request.location) &
                Attr("cuisine").eq(request.cuisine) &
                Attr("rating").gte(min_rating) &
                Attr("price_level").lte(request.budget)
        )

        items = response.get("Items", [])

        # Simple scoring mechanism: rating minus a penalty for price level
        for r in items:
            rating = float(r["rating"])
            price = float(r["price_level"])

            r["score"] = round(rating - (price * 0.2), 2)

        items.sort(key=lambda x: x["score"], reverse=True)

        return items[:5]


# Fast API Endpoints for recommendations
@app.post("/recommend")
def recommend(request: RecommendationRequest):
    service = RecommendationService()
    results = service.get_recommendations(request)
    return {"recommended_restaurants": results}


@app.get("/")
def health_check():
    return {"status": "API is running"}


# Lambda handler
handler = Mangum(app)
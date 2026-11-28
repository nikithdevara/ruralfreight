from fastapi import APIRouter

from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.bookings import router as bookings_router
from app.api.v1.endpoints.compatibility import router as compatibility_router
from app.api.v1.endpoints.documents import router as documents_router
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.notifications import router as notifications_router
from app.api.v1.endpoints.pooling import router as pooling_router
from app.api.v1.endpoints.profiles import router as profiles_router
from app.api.v1.endpoints.routes import router as routes_router
from app.api.v1.endpoints.shipments import router as shipments_router
from app.api.v1.endpoints.trips import router as trips_router
from app.api.v1.endpoints.vehicles import router as vehicles_router

api_v1_router = APIRouter()
api_v1_router.include_router(health_router)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(profiles_router)
api_v1_router.include_router(vehicles_router)
api_v1_router.include_router(shipments_router)
api_v1_router.include_router(documents_router)
api_v1_router.include_router(compatibility_router)
api_v1_router.include_router(pooling_router)
api_v1_router.include_router(routes_router)
api_v1_router.include_router(bookings_router)
api_v1_router.include_router(notifications_router)
api_v1_router.include_router(trips_router)

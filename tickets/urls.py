from rest_framework.routers import DefaultRouter
from tickets.views import TicketViewSet,CategoryViewSet

router = DefaultRouter()
router.register(r'tickets',TicketViewSet,basename='ticket')
router.register(r'categories',CategoryViewSet,basename='category')
urlpatterns = router.urls
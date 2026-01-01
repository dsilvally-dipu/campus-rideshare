# from django.urls import path
# from . import views

# # urlpatterns = [
# #     path("list/", views.ride_list, name="ride_list"),
# #     path("create/", views.create_ride, name="create_ride"),
# #     path("join/<int:ride_id>/", views.join_ride, name="join_ride"),
# #     path("cancel/<int:ride_id>/", views.cancel_ride, name="cancel_ride"),

# # # urlpatterns = [
#     # path("ride_list/", views.RideListView.as_view(), name="ride-list"),
#     # path("create/", views.RideCreateView.as_view(), name="ride-create"),
# # # ]

# urlpatterns = [
#     path("create/", views.create_ride, name="create_ride"),
#     path("ride_list/", views.ride_list, name="ride_list"),
#     # path("<int:ride_id>/join/", views.join_ride, name="join_ride"),
#     # path("<int:ride_id>/cancel/", views.cancel_ride, name="cancel_ride"),
# ]



from django.urls import path
from . import views

urlpatterns = [
    path("ride_list/", views.ride_list, name="ride_list"),
    path("offer/", views.offer_ride, name="offer_ride"),
    path("search/", views.search_rides, name="search_rides"),
    path("leave/<int:ride_id>/", views.leave_ride, name="leave_ride"),
    path("details/<int:ride_id>/", views.ride_details, name="ride_details"),
    path("details/<int:ride_id>/join/", views.join_ride, name="join_ride"),
    path("request/", views.request_ride, name="request_ride"),
    path("requests/", views.view_requests, name="view_requests"),
    path("requests/<int:ride_id>/accept/", views.accept_request, name="accept_request"),

    path("cancel/<int:ride_id>/", views.cancel_ride, name="cancel_ride"),

    path("ride/<int:ride_id>/cancel_request/", views.cancel_request, name="cancel_request"),
    path("ridechat/<int:chatroom_id>/", views.ride_chat, name="ride_chat"),
    
    path("ride/rate/<int:ride_id>/", views.rate_ride, name="rate_ride"),
    path("ride/complete/<int:ride_id>/", views.complete_ride, name="complete_ride"),
    path("profile/", views.profile, name="profile"),

    path("set-role/", views.set_role, name="set_role"),
    path("campus_redirect/", views.campus_redirect, name="campus_redirect"),
    path("ride/<int:ride_id>/cancel_offered_ride/", views.cancel_offered_ride, name="cancel_offered_ride")
]

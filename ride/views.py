
from django.shortcuts import render, redirect
from django.http import JsonResponse, HttpResponse
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse
from django.db import connection
import json


from django.shortcuts import render
from django.db import connection

from django.shortcuts import render, redirect
from django.db import connection
from django.contrib.auth.decorators import login_required


from django.shortcuts import render, redirect
from django.db import connection
from datetime import datetime


def ride_list(request):
    """
    Displays a list of all scheduled, requested, ongoing, and completed rides for the current user,
    including rating functionality for completed rides.
    """
    if "user_id" not in request.session:
        return redirect("login")
    
    current_user_id = request.session["user_id"]
    
    scheduled_rides_data = []
    requested_rides_data = []
    ongoing_rides_data = []
    completed_rides_data = []

    with connection.cursor() as cursor:
        # Ongoing rides
        cursor.execute("""
            SELECT 
                r.RideID, r.DateTime, r.VehicleType, r.AvailableSeats, r.Status,
                d.UserID AS driver_id, d.Name AS driver_name,
                l.LocationID AS destination_id, l.Destination AS destination_name,
                l.BaseFare,
                c.ChatRoomID,
                u.UserID AS passenger_id, u.Name AS passenger_name
            FROM ride r
            LEFT JOIN user d ON r.DriverID = d.UserID
            JOIN location l ON r.Destination = l.LocationID
            LEFT JOIN chatroom c ON r.RideID = c.RideID
            LEFT JOIN passenger_ride pr ON r.RideID = pr.RideID
            LEFT JOIN user u ON pr.UserID = u.UserID
            WHERE r.Status='Ongoing' 
              AND (r.DriverID=%s OR pr.UserID=%s)
            ORDER BY r.DateTime;
        """, [current_user_id, current_user_id])
        rides = cursor.fetchall()

        ride_map = {}
        for ride in rides:
            rid = ride[0]
            if rid not in ride_map:
                ride_map[rid] = {
                    'RideID': ride[0],
                    'DateTime': ride[1],
                    'VehicleType': ride[2],
                    'AvailableSeats': ride[3],
                    'Status': ride[4],
                    'DriverID': ride[5],
                    'DriverName': ride[6] if ride[6] else "Not Assigned",
                    'DestinationID': ride[7],
                    'DestinationName': ride[8],
                    'BaseFare': ride[9],
                    'ChatRoomID': ride[10],
                    'passengers': []
                }
            if ride[11]:
                ride_map[rid]['passengers'].append({'UserID': ride[11], 'Name': ride[12]})
        ongoing_rides_data = list(ride_map.values())

        # Requested rides
        cursor.execute("""
            SELECT 
                r.RideID, r.DateTime, r.Status,
                l.Destination AS destination_name,
                pr.UserID AS passenger_id
            FROM ride r
            JOIN passenger_ride pr ON r.RideID = pr.RideID
            JOIN location l ON r.Destination = l.LocationID
            WHERE r.Status='Requested' AND pr.UserID=%s
            ORDER BY r.DateTime;
        """, [current_user_id])
        requested_rides = cursor.fetchall()
        requested_rides_data = [
            {
                'RideID': r[0],
                'DateTime': r[1],
                'Status': r[2],
                'DestinationName': r[3],
                'PassengerID': r[4],
            }
            for r in requested_rides
        ]

        # Completed rides with rating info
        cursor.execute("""
            SELECT 
                r.RideID, r.DateTime, r.VehicleType, r.AvailableSeats, r.Status,
                d.UserID AS driver_id, d.Name AS driver_name,
                l.LocationID AS destination_id, l.Destination AS destination_name,
                l.BaseFare,
                c.ChatRoomID,
                (SELECT COUNT(*) FROM rating rt WHERE rt.RideID=r.RideID AND rt.RaterID=%s) AS is_rated
            FROM ride r
            LEFT JOIN user d ON r.DriverID = d.UserID
            JOIN location l ON r.Destination = l.LocationID
            LEFT JOIN chatroom c ON r.RideID = c.RideID
            LEFT JOIN passenger_ride pr ON r.RideID = pr.RideID
            WHERE r.Status='Completed'
              AND (r.DriverID=%s OR pr.UserID=%s)
            ORDER BY r.DateTime DESC;
        """, [current_user_id, current_user_id, current_user_id])
        completed_rides = cursor.fetchall()

        for ride in completed_rides:
            # Get passengers for this ride
            cursor.execute("""
                SELECT u.UserID, u.Name 
                FROM passenger_ride pr
                JOIN user u ON pr.UserID = u.UserID
                WHERE pr.RideID=%s
            """, [ride[0]])
            passengers = cursor.fetchall()
            passenger_list = [{'UserID': p[0], 'Name': p[1]} for p in passengers]

            # Determine if current user is driver or passenger
            is_driver = ride[5] == current_user_id
            is_passenger = any(p['UserID'] == current_user_id for p in passenger_list)

            completed_rides_data.append({
                'RideID': ride[0],
                'DateTime': ride[1],
                'VehicleType': ride[2],
                'AvailableSeats': ride[3],
                'Status': ride[4],
                'DriverID': ride[5],
                'DriverName': ride[6] if ride[6] else "Not Assigned",
                'DestinationID': ride[7],
                'DestinationName': ride[8],
                'BaseFare': ride[9],
                'ChatRoomID': ride[10],
                'is_rated': ride[11] > 0,
                'passengers': passenger_list,
                'is_driver': is_driver,
                'is_passenger': is_passenger,
            })

    context = {
        'ongoing_rides': ongoing_rides_data,
        'requested_rides': requested_rides_data,
        'completed_rides': completed_rides_data,
        'user_id': current_user_id,
    }
    return render(request, 'ride_list.html', context)


def search_rides(request):
    """
    Handles AJAX search queries to filter rides based on destination using raw SQL.
    This view returns a JSON response.
    """
    query = request.GET.get('q', '')
    results = []
    
    if query:
        with connection.cursor() as cursor:
            # Filter rides where the destination name contains the query string (case-insensitive)
            # The LIKE operator is used for the search
            cursor.execute("""
                SELECT 
                    r.RideID, u.Name, l.Destination, r.DateTime, r.AvailableSeats
                FROM 
                    ride AS r
                JOIN 
                    user AS u ON r.DriverID = u.UserID
                JOIN 
                    location AS l ON r.Destination = l.LocationID
                WHERE 
                    r.Status = 'Scheduled' AND l.Destination LIKE %s;
            """, [f'%{query}%'])
            rides_found = cursor.fetchall()

        results = [
            {
                'id': ride[0],
                'driver': ride[1],
                'destination': ride[2],
                'date_time': ride[3].strftime("%Y-%m-%d %H:%M"),
                'available_seats': ride[4]
            } for ride in rides_found
        ]
    
    return JsonResponse({'results': results})


def ride_details(request, ride_id):
    if "user_id" not in request.session:
        return redirect("login")

    current_user_id = request.session["user_id"]
    
    with connection.cursor() as cursor:
        # Fetch ride details along with ChatRoomID from chatroom table
        cursor.execute("""
            SELECT 
                r.RideID, r.DateTime, r.Status, r.VehicleType, r.AvailableSeats,
                l.Destination AS destination_name,
                r.DriverID,
                u.Name AS driver_name,
                (SELECT COUNT(*) FROM passenger_ride WHERE RideID = r.RideID AND UserID = %s) AS is_passenger,
                (SELECT COUNT(*) FROM rating WHERE RideID = r.RideID AND UserID = %s) AS is_rated,
                c.ChatRoomID
            FROM ride r
            JOIN location l ON r.Destination = l.LocationID
            LEFT JOIN user u ON r.DriverID = u.UserID
            LEFT JOIN chatroom c ON r.RideID = c.RideID
            WHERE r.RideID = %s
        """, [current_user_id, current_user_id, ride_id])
        
        ride_data = cursor.fetchone()

        if not ride_data:
            return redirect('find_rides')
            
        ride = {
            'RideID': ride_data[0],
            'DateTime': ride_data[1],
            'Status': ride_data[2],
            'VehicleType': ride_data[3],
            'AvailableSeats': ride_data[4],
            'destination_name': ride_data[5],
            'driver_id': ride_data[6],
            'driver_name': ride_data[7],
            'is_passenger': ride_data[8] > 0,
            'is_rated': ride_data[9] > 0,
            'ChatRoomID': ride_data[10]  # from chatroom table
        }

        # Fetch passengers
        cursor.execute("""
            SELECT u.Name
            FROM passenger_ride pr
            JOIN user u ON pr.UserID = u.UserID
            WHERE pr.RideID = %s
        """, [ride_id])
        passengers = [{'Name': row[0]} for row in cursor.fetchall()]

    is_driver = (current_user_id == ride['driver_id'])

    context = {
        'ride': ride,
        'passengers': passengers,
        'is_driver': is_driver,
        'is_passenger': ride['is_passenger'],
        'is_rated': ride['is_rated'],
    }
    return render(request, 'ride_details.html', context)

def join_ride(request, ride_id):
    """
    Allows a user to join or cancel a ride using raw SQL.
    A user can only be in one ride at a time.
    """
    if request.method == 'POST':
        current_user_id = request.session.get("user_id")
        if not current_user_id:
            messages.error(request, "You must be logged in to join a ride.")
            return redirect("login")

        with connection.cursor() as cursor:
            # ✅ Check if the user already joined THIS ride
            cursor.execute("""
                SELECT EXISTS(
                    SELECT 1 FROM passenger_ride
                    WHERE RideID = %s AND UserID = %s
                );
            """, [ride_id, current_user_id])
            already_joined = cursor.fetchone()[0]

            if already_joined:
                # ✅ Cancel ride (remove passenger and increment seats)
                cursor.execute("""
                    DELETE FROM passenger_ride WHERE RideID = %s AND UserID = %s;
                """, [ride_id, current_user_id])

                cursor.execute("""
                    UPDATE ride
                    SET AvailableSeats = AvailableSeats + 1
                    WHERE RideID = %s;
                """, [ride_id])

                # 🔄 Check updated seats and fix status
                cursor.execute("""
                    SELECT AvailableSeats, Status
                    FROM ride WHERE RideID = %s;
                """, [ride_id])
                seats, status = cursor.fetchone()

                if status == "Ongoing" and seats > 0:
                    cursor.execute("""
                        UPDATE ride SET Status = 'Scheduled'
                        WHERE RideID = %s;
                    """, [ride_id])

                messages.success(request, "You have left the ride.")
                return redirect('ride_details', ride_id=ride_id)

            # ✅ If not joined, check if they are already in another ride
            cursor.execute("""
                SELECT RideID FROM passenger_ride WHERE UserID = %s;
            """, [current_user_id])
            existing_ride = cursor.fetchone()

            if existing_ride:
                messages.error(request, "You can only be part of one ride at a time.")
                return redirect('ride_details', ride_id=ride_id)

            # ✅ Check ride details
            cursor.execute("""
                SELECT AvailableSeats, DriverID FROM ride WHERE RideID = %s;
            """, [ride_id])
            ride_data = cursor.fetchone()

            if ride_data and ride_data[0] > 0 and ride_data[1] != current_user_id:
                # ✅ Join the ride
                cursor.execute("""
                    INSERT INTO passenger_ride (RideID, UserID)
                    VALUES (%s, %s);
                """, [ride_id, current_user_id])

                cursor.execute("""
                    UPDATE ride
                    SET AvailableSeats = AvailableSeats - 1
                    WHERE RideID = %s;
                """, [ride_id])

                # 🔄 Check new seats and update status
                cursor.execute("""
                    SELECT AvailableSeats FROM ride WHERE RideID = %s;
                """, [ride_id])
                seats = cursor.fetchone()[0]

                if seats <= 0:
                    cursor.execute("""
                        UPDATE ride SET Status = 'Ongoing'
                        WHERE RideID = %s;
                    """, [ride_id])
                else:
                    cursor.execute("""
                        UPDATE ride SET Status = 'Scheduled'
                        WHERE RideID = %s;
                    """, [ride_id])

                messages.success(request, "You have successfully joined the ride!")
            elif ride_data and ride_data[1] == current_user_id:
                messages.error(request, "You cannot join your own ride.")
            else:
                messages.error(request, "Sorry, this ride is full or does not exist.")

    return redirect("ride_details", ride_id=ride_id)


def leave_ride(request, ride_id):
    
    if request.method == 'POST':
        current_user_id = request.user.UserID

        with connection.cursor() as cursor:
            # Delete the passenger ride entry
            cursor.execute("""
                DELETE FROM passenger_ride
                WHERE RideID_id = %s AND UserID_id = %s;
            """, [ride_id, current_user_id])
            
            # Check how many rows were affected to see if the user was on the ride
            if cursor.rowcount > 0:
                # Increment the available seats
                cursor.execute("""
                    UPDATE ride SET AvailableSeats = AvailableSeats + 1 WHERE RideID = %s;
                """, [ride_id])
                messages.info(request, "You have left the ride.")
            else:
                messages.warning(request, "You were not a passenger on this ride.")

    return redirect('ride_details', ride_id=ride_id)

def request_ride(request):
    if "user_id" not in request.session:
        return redirect("login")

    passenger_id = request.session["user_id"]

    if request.method == "POST":
        destination_id = request.POST.get("destination")
        datetime = request.POST.get("datetime")

        if not destination_id or not datetime:
            messages.error(request, "Please select destination and date/time.")
            return redirect("request_ride")

        with connection.cursor() as cursor:
            
            cursor.execute("""
                INSERT INTO ride (DateTime, Status, VehicleType, AvailableSeats, DriverID, Destination)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, [datetime, 'Requested', 'Requested', 1, None, destination_id])
            ride_id = cursor.lastrowid

            
            cursor.execute("""
                INSERT INTO passenger_ride (RideID, UserID)
                VALUES (%s, %s)
            """, [ride_id, passenger_id])
            cursor.execute("""
                INSERT INTO chatroom (RideID, TeamupID)
                VALUES (%s, %s)
            """, [ride_id, None])

        messages.success(request, "Ride requested successfully!")
        return redirect("ride_list")
    with connection.cursor() as cursor:
        cursor.execute("SELECT LocationID, Destination FROM location;")
        locations = cursor.fetchall()

    return render(request, "request_ride.html", {"locations": locations})


def view_requests(request):
    if "user_id" not in request.session:
        return redirect("login")

    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT r.RideID, r.DateTime, l.Destination, u.Name AS passenger_name
            FROM ride r
            JOIN location l ON r.Destination = l.LocationID
            JOIN passenger_ride pr ON r.RideID = pr.RideID
            JOIN user u ON pr.UserID = u.UserID
            WHERE r.Status = 'Requested' AND r.DriverID IS NULL
        """)
        requests = [
            {"RideID": r[0], "DateTime": r[1], "Destination": r[2], "PassengerName": r[3]}
            for r in cursor.fetchall()
        ]

    return render(request, "view_requests.html", {"requests": requests})

def cancel_offered_ride(request, ride_id):
    """
    Handles the cancellation of an offered ride by a driver.
    """
    if "user_id" not in request.session:
        return redirect("login")

    driver_id = request.session["user_id"]

    try:
        with connection.cursor() as cursor:
            # Delete any passengers who may have been in the ride first
            cursor.execute("""
                DELETE FROM passenger_ride
                WHERE RideID = %s
            """, [ride_id])
            cursor.execute("""
                DELETE FROM ride
                WHERE RideID = %s AND DriverID = %s
            """, [ride_id, driver_id])
        print(f"Ride {ride_id} successfully canceled by driver {driver_id}")

    except Exception as e:
        # Note: 'messages' must be imported if you use it.
        # messages.error(request, f"An error occurred: {e}")
        print(f"Error canceling ride {ride_id}: {e}")

    return redirect("offer_ride")
def offer_ride(request):
    driver_id = request.session.get("user_id")
    if not driver_id:
        # Note: 'messages' must be imported if you use it.
        # from django.contrib import messages
        # messages.error(request, "You must be logged in to offer a ride.")
        return redirect("login")

    if request.method == 'POST':
        destination_id = request.POST.get('destination')
        date_time = request.POST.get('date_time')
        vehicle_type = request.POST.get('vehicle_type')
        available_seats = request.POST.get('available_seats')

        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO ride (DriverID, DateTime, Destination, Status, VehicleType, AvailableSeats)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, [driver_id, date_time, destination_id, 'Scheduled', vehicle_type, available_seats])
                new_ride_id = cursor.lastrowid
            
            # Note: 'messages' must be imported if you use it.
            # messages.success(request, "Your ride has been successfully offered!")
            return redirect('ride_details', ride_id=new_ride_id)

        except Exception as e:
            # Note: 'messages' and 'reverse' must be imported.
            # from django.contrib import messages
            # from django.urls import reverse
            # messages.error(request, f"An error occurred: {e}")
            return redirect(reverse('offer_ride'))

    # This block handles GET requests and re-renders the page on a POST error
    with connection.cursor() as cursor:
        cursor.execute("SELECT LocationID, Destination FROM location")
        locations = cursor.fetchall()

        cursor.execute("""
            SELECT r.RideID, r.DateTime, l.Destination, u.Name
            FROM ride r
            JOIN location l ON r.Destination = l.LocationID
            LEFT JOIN passenger_ride pr ON r.RideID = pr.RideID
            LEFT JOIN user u ON pr.UserID = u.UserID
            WHERE r.Status = 'Requested' AND r.DriverID IS NULL
        """)
        requested_rides = [
            {"ride_id": row[0], "date_time": row[1], "destination": row[2], "passenger_name": row[3]}
            for row in cursor.fetchall()
        ]
        
        # New query to show rides offered by the current user
        cursor.execute("""
            SELECT r.RideID, r.DateTime, l.Destination, r.Status, r.VehicleType, r.AvailableSeats
            FROM ride r
            JOIN location l ON r.Destination = l.LocationID
            WHERE r.DriverID = %s
            ORDER BY r.DateTime;
        """, [driver_id])
        offered_rides = [
            {
                "ride_id": row[0],
                "date_time": row[1],
                "destination": row[2],
                "status": row[3],
                "vehicle_type": row[4],
                "available_seats": row[5]
            }
            for row in cursor.fetchall()
        ]

    context = {
        'locations': locations,
        'requested_rides': requested_rides,
        'offered_rides': offered_rides,  # The new data
    }
    return render(request, 'offer_ride.html', context)


def cancel_ride(request, ride_id):
    if "user_id" not in request.session:
        return redirect("login")

    user_id = request.session["user_id"]
    cancel_reason = request.POST.get("cancel_reason", "No reason provided")

    try:
        with connection.cursor() as cursor:
            # Check if current user is the driver of this ride
            cursor.execute("""
                SELECT DriverID FROM ride WHERE RideID=%s
            """, [ride_id])
            row = cursor.fetchone()

            if row and row[0] == user_id:
                # Driver is cancelling the ride
                cursor.execute("""
                    UPDATE ride
                    SET Status='Cancelled', Cancel_reason=%s
                    WHERE RideID=%s AND DriverID=%s
                """, [cancel_reason, ride_id, user_id])

                messages.success(request, "Your ride has been cancelled successfully.")

            else:
                # Passenger cancelling their request (removing from passenger_ride table)
                cursor.execute("""
                    DELETE FROM passenger_ride 
                    WHERE RideID=%s AND UserID=%s
                """, [ride_id, user_id])

                messages.success(request, "You have cancelled your ride request.")

    except Exception as e:
        messages.error(request, f"Error cancelling ride: {e}")

    return redirect("ride_list")


def cancel_request(request, ride_id):
    if "user_id" not in request.session:
        return redirect("login")

    passenger_id = request.session["user_id"]

    try:
        with connection.cursor() as cursor:
            # First, delete the passenger's entry from the ride
            cursor.execute("""
                DELETE FROM passenger_ride
                WHERE RideID = %s AND UserID = %s
            """, [ride_id, passenger_id])
            if cursor.rowcount == 0:
                # Not this user's request, so leave the ride alone
                return redirect("ride_list")

            # Then, update the ride's status to 'Cancelled'
            # This is a better approach than deleting the ride record
            cursor.execute("""
                UPDATE ride
                SET Status = 'Cancelled'
                WHERE RideID = %s
            """, [ride_id])

        print(f"Ride {ride_id} cancelled by user {passenger_id}")

    except Exception as e:
        # It's good practice to log errors, especially for database operations.
        print(f"Error cancelling ride {ride_id}: {e}")

    return redirect("ride_list")
from django.shortcuts import render, redirect
from django.db import connection

def accept_request(request, ride_id):
    """
    Allows a driver to accept a pending ride request.
    """

    if "user_id" not in request.session:
        return redirect("login")

    user_id = request.session["user_id"]

    if request.method == "POST":
        try:
            vehicle_type = request.POST.get("vehicle_type")
            available_seats = request.POST.get("available_seats")

            if not vehicle_type or not available_seats:
                # messages.error(request, "Vehicle type and available seats are required.")
                return redirect("offer_ride")

            available_seats = int(available_seats)

            with connection.cursor() as cursor:
                # Check if the ride is still available
                cursor.execute("""
                    SELECT UserID FROM passenger_ride
                    WHERE RideID = %s
                """, [ride_id])
                passenger_row = cursor.fetchone()

                if not passenger_row:
                    # messages.error(request, "This ride request is no longer available.")
                    return redirect("offer_ride")

                passenger_id = passenger_row[0]

                # Update ride with driver info
                cursor.execute("""
                    UPDATE ride
                    SET DriverID=%s, VehicleType=%s, AvailableSeats=%s, Status='Ongoing'
                    WHERE RideID=%s AND Status='Requested'
                """, [user_id, vehicle_type, available_seats, ride_id])

                if cursor.rowcount == 0:
                    # messages.error(request, "Ride already accepted.")
                    return redirect("offer_ride")

            return redirect("ride_details", ride_id=ride_id)

        except (ValueError, Exception) as e:
            # messages.error(request, f"An error occurred: {e}")
            return redirect("offer_ride")

    # 👇 This part ensures GET shows the form
    return render(request, "accept_request.html", {"ride_id": ride_id})


def ride_chat(request, chatroom_id):
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('login')

    with connection.cursor() as cursor:
        # Only the driver and passengers can read or post in a ride's chat
        cursor.execute("""
            SELECT 1
            FROM chatroom cr
            JOIN ride r ON r.RideID = cr.RideID
            LEFT JOIN passenger_ride pr ON pr.RideID = r.RideID AND pr.UserID = %s
            WHERE cr.ChatRoomID = %s AND (r.DriverID = %s OR pr.UserID IS NOT NULL)
        """, [user_id, chatroom_id, user_id])
        if not cursor.fetchone():
            return redirect('ride_list')

        # Fetch messages
        cursor.execute("""
            SELECT c.ChatID, c.SenderID, u.Name, c.Message, c.Timestamp
            FROM chats c
            JOIN user u ON c.SenderID = u.UserID
            WHERE c.ChatRoomID = %s
            ORDER BY c.Timestamp ASC
        """, [chatroom_id])
        messages = cursor.fetchall()

    if request.method == 'POST':
        message = request.POST.get('message')
        with connection.cursor() as cursor:
            cursor.execute("""
                INSERT INTO chats (ChatRoomID, SenderID, Message, Timestamp)
                VALUES (%s, %s, %s, NOW())
            """, [chatroom_id, user_id, message])
        return redirect('ride_chat', chatroom_id=chatroom_id)

    return render(request, 'ride_chat.html', {
        'chatroom_id': chatroom_id,
        'messages': messages,
        'user_id': user_id
    })


def rate_ride(request, ride_id):
    if "user_id" not in request.session:
        return redirect("login")

    rater_id = request.session["user_id"]

    with connection.cursor() as cursor:
        # Get ride info and driver
        cursor.execute("SELECT DriverID FROM ride WHERE RideID=%s", [ride_id])
        ride_row = cursor.fetchone()
        if not ride_row:
            messages.error(request, "Ride not found.")
            return redirect("ride_list")
        driver_id = ride_row[0]

        # Prevent rating own ride
        if driver_id == rater_id:
            messages.error(request, "You cannot rate your own ride.")
            return redirect("ride_details", ride_id=ride_id)

        # Check if already rated
        cursor.execute("""
            SELECT 1 FROM rating
            WHERE RideID=%s AND RaterID=%s
        """, [ride_id, rater_id])
        if cursor.fetchone():
            messages.error(request, "You have already rated this ride.")
            return redirect("ride_details", ride_id=ride_id)

    if request.method == "POST":
        score = int(request.POST.get("score", 0))
        comments = request.POST.get("comments", "")

        with connection.cursor() as cursor:
            cursor.execute("""
                INSERT INTO rating (RideID, RaterID, Score, Comments, RatedDate)
                VALUES (%s, %s, %s, %s, NOW())
            """, [ride_id, rater_id, score, comments])

        messages.success(request, "Ride rated successfully!")
        return redirect("ride_details", ride_id=ride_id)

    return render(request, "rate_ride.html", {"ride_id": ride_id, "driver_id": driver_id})
def driver_profile(request, driver_id):
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT AVG(Score) FROM rating
            WHERE RideID IN (
                SELECT RideID FROM ride WHERE DriverID=%s
            )
        """, [driver_id])
        avg_rating = cursor.fetchone()[0]

        cursor.execute("""
            SELECT r.Score, r.Comments, u.Name
            FROM rating r
            JOIN user u ON r.RaterID=u.UserID
            WHERE r.RideID IN (
                SELECT RideID FROM ride WHERE DriverID=%s
            )
            ORDER BY r.RatedDate DESC
            LIMIT 5
        """, [driver_id])
        recent_ratings = cursor.fetchall()

    return render(request, "driver_profile.html", {
        "driver_id": driver_id,
        "avg_rating": round(avg_rating,2) if avg_rating else "No ratings",
        "recent_ratings": recent_ratings
    })



def complete_ride(request, ride_id):
    if request.method == "POST":
        with connection.cursor() as cursor:
            # Update the ride status to Completed
            cursor.execute("UPDATE ride SET Status=%s WHERE RideID=%s", ["Completed", ride_id])
        # Redirect back to ride details
        return redirect("ride_details", ride_id=ride_id)
    # If GET request, just redirect
    return redirect("ride_details", ride_id=ride_id)

def set_role(request):
    if "user_id" not in request.session:
        return redirect("login")

    user_id = request.session["user_id"]

    with connection.cursor() as cursor:
        
        cursor.execute("""
            SELECT pr.RideID
            FROM passenger_ride pr
            JOIN ride r ON pr.RideID = r.RideID
            WHERE pr.UserID=%s AND r.Status IN ('Ongoing', 'Scheduled', 'Requested')
            LIMIT 1
        """, [user_id])
        row = cursor.fetchone()
        if row:
            return redirect("ride_list")
        cursor.execute("""
            SELECT RideID
            FROM ride
            WHERE DriverID=%s AND Status IN ('Ongoing', 'Scheduled','Requested')
            LIMIT 1
        """, [user_id])
        row = cursor.fetchone()
        if row:
            return redirect("ride_details",ride_id=row)

    if request.method == "POST":
        role = request.POST.get("role")

        with connection.cursor() as cursor:
            if role == "driver":
                cursor.execute("UPDATE user SET is_driver=1, is_passenger=0 WHERE UserID=%s", [user_id])
                return redirect("offer_ride")
            elif role == "passenger":
                cursor.execute("UPDATE user SET is_driver=0, is_passenger=1 WHERE UserID=%s", [user_id])
                return redirect("ride_list")

    return render(request, "role_selection.html")

    

def complete_ride(request, ride_id):
    user_id = request.session.get('user_id')

    # Check if current user is driver
    with connection.cursor() as cursor:
        cursor.execute("SELECT DriverID, Status FROM ride WHERE RideID=%s", [ride_id])
        ride = cursor.fetchone()
        if not ride:
            messages.error(request, "Ride not found.")
            return redirect('ride_list')
        
        driver_id, status = ride
        if driver_id != user_id:
            messages.error(request, "You are not authorized to complete this ride.")
            return redirect('ride_details', ride_id=ride_id)
        
        # Mark ride as Completed
        cursor.execute("UPDATE ride SET Status='Completed' WHERE RideID=%s", [ride_id])

    messages.success(request, "Ride marked as completed. Passengers can now rate it.")
    return redirect('ride_details', ride_id=ride_id)



def rate_ride(request, ride_id):
    user_id = request.session.get('user_id')
    
    if request.method == 'POST':
        score = request.POST.get('score')
        comments = request.POST.get('comments', '')
        
        with connection.cursor() as cursor:
            cursor.execute("""
                INSERT INTO rating (RideID, RaterID, Score, Comments, RatedDate)
                VALUES (%s, %s, %s, %s, NOW())
            """, [ride_id, user_id, score, comments])
        
        messages.success(request, "Your rating has been submitted!")
        return redirect('ride_list')
    
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT r.RideID, r.VehicleType, r.DateTime, r.Status, u.Name AS DriverName, l.Destination
            FROM ride r
            JOIN user u ON r.DriverID = u.UserID
            JOIN location l ON r.Destination = l.LocationID
            WHERE r.RideID=%s
        """, [ride_id])
        ride = cursor.fetchone()
    
    if not ride:
        messages.error(request, "Ride not found.")
        return redirect('ride_list')
    
    ride_data = {
        'RideID': ride[0],
        'VehicleType': ride[1],
        'DateTime': ride[2],
        'Status': ride[3],
        'DriverName': ride[4],
        'Destination': ride[5],
    }
    
    return render(request, 'rate_ride.html', {'ride': ride_data})



def campus_redirect(request):
    if "user_id" not in request.session:
        return redirect("login")
    
    user_id = request.session["user_id"]

    with connection.cursor() as cursor:
        # Check if user is a passenger in any ongoing/scheduled ride
        cursor.execute("""
            SELECT r.RideID
            FROM ride r
            JOIN passenger_ride pr ON r.RideID = pr.RideID
            WHERE pr.UserID = %s
              AND r.Status IN ('Scheduled', 'Ongoing')
            LIMIT 1
        """, [user_id])
        passenger_ride = cursor.fetchone()

        if passenger_ride:
            return redirect("ride_details", ride_id=passenger_ride[0])

        # Check if user is a driver in any ongoing/scheduled ride
        cursor.execute("""
            SELECT RideID
            FROM ride
            WHERE DriverID = %s
              AND Status IN ('Scheduled', 'Ongoing')
            LIMIT 1
        """, [user_id])
        driver_ride = cursor.fetchone()

        if driver_ride:
            return redirect("ride_details", ride_id=driver_ride[0])

    # If not involved in any ride, go to role selection
    return redirect("set_role")



from django.db import connection
from django.shortcuts import render, redirect

def profile(request):
    if "user_id" not in request.session:
        return redirect("login")

    user_id = request.session["user_id"]

    with connection.cursor() as cursor:
        # User info
        cursor.execute("""
            SELECT Name, Email, Phone, is_driver, is_passenger
            FROM user
            WHERE UserID=%s
        """, [user_id])
        user_row = cursor.fetchone()
        if not user_row:
            return redirect("login")

        name, email, phone, is_driver, is_passenger = user_row

        # Average rating for driver
        cursor.execute("""
            SELECT AVG(r.Score), COUNT(r.RatingID)
            FROM rating r
            JOIN ride rd ON r.RideID = rd.RideID
            WHERE rd.DriverID = %s
        """, [user_id])
        rating_row = cursor.fetchone()
        avg_rating = round(rating_row[0], 2) if rating_row[0] else 0
        total_ratings = rating_row[1]

        # Recent comments (optional)
        cursor.execute("""
            SELECT r.Score, r.Comments, u.Name
            FROM rating r
            JOIN ride rd ON r.RideID = rd.RideID
            JOIN user u ON r.RaterID = u.UserID
            WHERE rd.DriverID = %s
            ORDER BY r.RatedDate DESC LIMIT 5
        """, [user_id])
        comments = cursor.fetchall()

    context = {
        "name": name,
        "email": email,
        "phone": phone,
        "is_driver": is_driver,
        "is_passenger": is_passenger,
        "avg_rating": avg_rating,
        "total_ratings": total_ratings,
        "comments": comments,
    }

    return render(request, "profile.html", context)

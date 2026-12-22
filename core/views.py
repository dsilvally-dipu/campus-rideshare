from django.shortcuts import render, redirect
from django.db import IntegrityError, connection
from datetime import datetime
from django.contrib import messages
from django.contrib.auth.hashers import check_password, make_password
from django.http import JsonResponse
def index(request):
    return render(request, 'index.html')


def teamup_join(request):
    if request.method == 'POST':
        user_id = request.session.get("user_id")
        if not user_id:
            return redirect('login')
        
        teamup_id = request.POST.get('teamup_id')

        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT COUNT(*) 
                FROM passenger_teamup 
                WHERE TeamupID = %s AND UserID = %s
            """, [teamup_id, user_id])
            already_joined = cursor.fetchone()[0]

            if already_joined == 0:
                cursor.execute("""
                    INSERT INTO passenger_teamup (TeamupID, UserID)
                    VALUES (%s, %s)
                """, [teamup_id, user_id])

    return redirect('teamup')

def search_location(request):
    query = request.GET.get('q', '')
    results = []

    if query:
        with connection.cursor() as cursor:
            cursor.execute("SELECT Destination FROM location WHERE Destination LIKE %s LIMIT 10", [f"%{query}%"])
            rows = cursor.fetchall()
            results = [row[0] for row in rows]

    return JsonResponse(results, safe=False)

def teamup_leave(request):

    if request.method == 'POST':
        user_id = request.session.get("user_id")
        teamup_id = request.POST.get('teamup_id')
        with connection.cursor() as cursor:
            cursor.execute(
                "DELETE FROM passenger_teamup WHERE TeamupID=%s AND UserID=%s",
                [teamup_id, user_id]
            )
    return redirect('teamup')



def teamup_create(request):
    user_id = request.session.get("user_id")
    user_sex = None
    
    with connection.cursor() as cursor:
        cursor.execute("SELECT Sex FROM user WHERE UserID = %s", [user_id])
        row = cursor.fetchone()
        
        user_sex = row[0]
    if request.method == 'POST':
        startloc = request.POST.get('startlocation')
        destination = request.POST.get('SharedDestination')
        timing = request.POST.get('SharedTiming')
        female_only = 1 if request.POST.get('FemaleOnly') == 'on' else 0
        vehicle_type = request.POST.get('VehicleType')
        tmneed= request.POST.get('TeammatesNeeded')

        with connection.cursor() as cursor:
            cursor.execute("""
                INSERT INTO teamup (UserID, StartLocation, SharedDestination, SharedTiming, FemaleOnly, VehicleType,TeammatesNeeded)
                VALUES (%s, %s, %s, %s, %s, %s,%s)
            """, [user_id, startloc, destination, timing, female_only, vehicle_type,tmneed])
            teamup_id = cursor.lastrowid
            cursor.execute("INSERT INTO chatroom (TeamupID) VALUES (%s)", [teamup_id])
            cursor.execute("INSERT INTO passenger_teamup (TeamupID, UserID) VALUES (%s, %s)", [teamup_id, user_id])
        return redirect('teamup')

    return render(request, 'teamup_create.html', {
        "user_sex": user_sex
    })


def register(request):
    if request.method == 'POST':
        userid = request.POST.get('user_id')
        name = request.POST.get('name')
        email = request.POST.get('email')
        password = request.POST.get('password')
        phone = request.POST.get('phone')
        sex = request.POST.get('sex')
        dept = request.POST.get('department')

        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO user (UserID, Name, Email, Password, Phone, Sex, Department,is_driver,is_passenger)
                    VALUES (%s, %s, %s, %s, %s, %s, %s,%s,%s)
                """, [userid, name, email, make_password(password), phone, sex, dept,0,0])
        except IntegrityError:
            messages.error(request, "That user ID, email or phone number is already registered.")
        else:
            messages.success(request, "Registration successful! Please log in.")
            return redirect('/login/')

    return render(request, 'register.html')


def login(request):
    if "user_id" in request.session:
        next_page = request.GET.get("next", "")
        if next_page == "rideshare":
            return redirect("role_selection")
        elif next_page == "teamup":
            return redirect("teamup")
        return redirect("core")
    
    if request.method == 'POST':
        userid = request.POST.get('userID')
        password = request.POST.get('password')
        next_page = request.POST.get('next', request.GET.get('next', ''))  # 👈 capture "next"

        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT UserID, Name, Password FROM user
                WHERE UserID=%s
            """, [userid])
            user = cursor.fetchone()

        if user and check_password(password, user[2]):
            request.session['user_id'] = user[0] 
            request.session['name'] = user[1]
            messages.success(request, "Login successful!")

            # Decide redirect based on where they came from
            if next_page == "rideshare":
                return redirect("role_selection")
            elif next_page == "teamup":
                return redirect("teamup")   # 👈 goes to teamup list
            else:
                return redirect("core")  # fallback home
        else:
            messages.error(request, "Invalid UserID or Password!")

    return render(request, 'login.html')

def logout(request):
    request.session.flush()
    messages.success(request, "Logged out successfully!")
    return redirect('/core/')

def role_selection(request):
    if "user_id" not in request.session:
        return redirect("login")

    if request.method == "POST":
        role = request.POST.get("role")

        # optionally update DB if you want to store the role
        with connection.cursor() as cursor:
            if role == "passenger":
                cursor.execute("UPDATE user SET is_passenger = 1, is_driver = 0 WHERE UserID = %s", [request.session["user_id"]])
                return redirect("ride_list")
            elif role == "driver":
                cursor.execute("UPDATE user SET is_driver = 1, is_passenger = 0 WHERE UserID = %s", [request.session["user_id"]])
                return redirect("offer_ride")

    # always show the choice page instead of auto-redirecting
    return render(request, "role_selection.html")



def details(request):
    return 

def teamup_chat(request, chatroom_id):
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('login')

    with connection.cursor() as cursor:
        # Only people in the team-up can read or post in its chat
        cursor.execute("""
            SELECT 1
            FROM chatroom cr
            JOIN passenger_teamup p ON p.TeamupID = cr.TeamupID
            WHERE cr.ChatRoomID = %s AND p.UserID = %s
        """, [chatroom_id, user_id])
        if not cursor.fetchone():
            return redirect('teamup')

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
        return redirect('teamup_chat', chatroom_id=chatroom_id)

    return render(request, 'teamup_chat.html', {
        'chatroom_id': chatroom_id,
        'messages': messages,
        'user_id': user_id
    })

def delete_teamup(request):
    if request.method == "POST":
        user_id = request.session.get("user_id")
        teamup_id = request.POST.get("teamup_id")
        with connection.cursor() as cursor:
            # Only the person who created a team-up can delete it
            cursor.execute(
                "SELECT 1 FROM teamup WHERE TeamupID = %s AND UserID = %s",
                [teamup_id, user_id]
            )
            if not cursor.fetchone():
                return redirect('teamup')

            cursor.execute("""
                DELETE c FROM chats c
                JOIN chatroom cr ON c.ChatRoomID = cr.ChatRoomID
                WHERE cr.TeamupID = %s
            """, [teamup_id])

            # 2. Delete chatrooms related to this teamup
            cursor.execute("DELETE FROM chatroom WHERE TeamupID = %s", [teamup_id])

            # 3. Delete passengers of this teamup
            cursor.execute("DELETE FROM passenger_teamup WHERE TeamupID = %s", [teamup_id])

            # 4. Finally, delete the teamup itself
            cursor.execute("DELETE FROM teamup WHERE TeamupID = %s", [teamup_id])

    return redirect('teamup')
from datetime import datetime
from django.shortcuts import render, redirect
from django.db import connection

def teamup_list(request):
    if "user_id" not in request.session:
        return redirect("login")

    user_id = request.session["user_id"]
    now = datetime.now()
    female_only_filter = request.GET.get('female_only') == '1'
    location = request.GET.get("from")
    des = request.GET.get("to")
    time = request.GET.get("Timing")

    with connection.cursor() as cursor:
        cursor.execute("SELECT Sex FROM user WHERE UserID = %s", [user_id])
        user_sex = cursor.fetchone()[0]
    with connection.cursor() as cursor:
        cursor.execute("SELECT TeamupID FROM passenger_teamup WHERE UserID = %s", [user_id])
        joined_teamups = [row[0] for row in cursor.fetchall()]

    with connection.cursor() as cursor:
        if female_only_filter:
            cursor.execute("""
                SELECT t.TeamupID, t.UserID, t.StartLocation, t.SharedDestination, t.SharedTiming, 
                       t.FemaleOnly, t.VehicleType,t.TeammatesNeeded,
                       (SELECT COUNT(*) FROM passenger_teamup p WHERE p.TeamupID = t.TeamupID) AS passenger_count,
                       (SELECT COUNT(*) FROM passenger_teamup p WHERE p.TeamupID = t.TeamupID AND p.UserID=%s) AS is_joined
                FROM teamup t
                WHERE t.FemaleOnly = 1
                ORDER BY t.SharedTiming ASC
            """, [user_id])
        else:
            cursor.execute("""
                SELECT t.TeamupID, t.UserID, t.StartLocation, t.SharedDestination, t.SharedTiming, 
                       t.FemaleOnly, t.VehicleType,t.TeammatesNeeded,
                       (SELECT COUNT(*) FROM passenger_teamup p WHERE p.TeamupID = t.TeamupID) AS passenger_count,
                       (SELECT COUNT(*) FROM passenger_teamup p WHERE p.TeamupID = t.TeamupID AND p.UserID=%s) AS is_joined
                FROM teamup t
                ORDER BY t.SharedTiming ASC
            """, [user_id])

        rows = cursor.fetchall()

    my_teamups = []
    user_teamups = []
    other_teamups = []

    for teamup_id, creator_id, startlocation, destination, timing, female_only, vehicle_type,tmneed, passenger_count, is_joined in rows:
        if female_only and user_sex != 'F':
            continue
        with connection.cursor() as cursor:
            cursor.execute("SELECT ChatRoomID FROM chatroom WHERE TeamupID = %s", [teamup_id])
            chatroom_row = cursor.fetchone()
            chatroom_id = chatroom_row[0] if chatroom_row else None
        already_in_another = len(joined_teamups) > 0 and teamup_id not in joined_teamups and creator_id != user_id

        teamup = {
            'id': teamup_id,
            'creator_id': creator_id,
            'startloc': startlocation,
            'destination': destination,
            'timing': timing,
            'vehicle_type': vehicle_type,
            'tmneed':tmneed,
            'passenger_count': passenger_count,
            'is_joined': bool(is_joined) or creator_id == user_id,
            'can_join': not already_in_another and not bool(is_joined) and creator_id != user_id,
            'is_past': timing < now,
            'can_delete': creator_id == user_id,
            'chatroom_id': chatroom_id,
            'tmd': tmneed - passenger_count,
            'tmdok':(tmneed - passenger_count)>0,
        }
        if creator_id == user_id:
            my_teamups.append(teamup)
        elif  destination == des  and startlocation==location:
            user_teamups.append(teamup)
        else:
            other_teamups.append(teamup)

    return render(request, 'teamup_list.html', {
        'my_teamups': my_teamups,
        'user_teamups': user_teamups,
        'other_teamups': other_teamups,
        'user_sex': user_sex,
        'female_only_filter': female_only_filter
    })

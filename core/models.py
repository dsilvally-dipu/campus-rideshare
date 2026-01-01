from django.db import models

class User(models.Model):
    UserID = models.IntegerField(primary_key=True)
    Name = models.CharField(max_length=100)
    Email = models.EmailField(unique=True)
    Password = models.CharField(max_length=255)
    Phone = models.CharField(max_length=15, unique=True)
    Sex = models.CharField(max_length=6, choices=[('M', 'Male'), ('F', 'Female'), ('Other', 'Other')])
    Department = models.CharField(max_length=50, null=True, blank=True)
    is_passenger = models.BooleanField(default=0)
    is_driver = models.BooleanField(default=0)

    class Meta:
        db_table = "user"


class Location(models.Model):
    LocationID = models.AutoField(primary_key=True)
    Destination = models.CharField(max_length=255)
    BaseFare = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    PerKmFare = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    PerMinuteFare = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)

    class Meta:
        db_table = "location"


class Teamup(models.Model):
    TeamupID = models.AutoField(primary_key=True)
    UserID = models.ForeignKey(User, on_delete=models.CASCADE, db_column="UserID")
    StartLocation = models.CharField(max_length=255)
    SharedDestination = models.CharField(max_length=255)
    SharedTiming = models.DateTimeField()
    FemaleOnly = models.BooleanField(default=0)
    VehicleType = models.CharField(max_length=50)
    TeammatesNeeded = models.IntegerField(default=1)
    class Meta:
        db_table = "teamup"


class PassengerTeamup(models.Model):
    TeamupID = models.ForeignKey(Teamup, on_delete=models.CASCADE, db_column="TeamupID")
    UserID = models.ForeignKey(User, on_delete=models.CASCADE, db_column="UserID")

    class Meta:
        db_table = "passenger_teamup"
        unique_together = ("TeamupID", "UserID")


class Ride(models.Model):
    RideID = models.AutoField(primary_key=True)
    DriverID = models.ForeignKey(User, on_delete=models.CASCADE, db_column="DriverID", null=True, blank=True)

    DateTime = models.DateTimeField()
    Destination = models.ForeignKey(Location, on_delete=models.CASCADE, db_column="Destination")
    Status = models.CharField(max_length=20, choices=[
        
        ('Scheduled', 'Scheduled'),
        ('Ongoing', 'Ongoing'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled')
    ])
    VehicleType = models.CharField(max_length=50)
    AvailableSeats = models.IntegerField()
    Cancel_reason = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        db_table = "ride"


class PassengerRide(models.Model):
    RideID = models.ForeignKey(Ride, on_delete=models.CASCADE, db_column="RideID")
    UserID = models.ForeignKey(User, on_delete=models.CASCADE, db_column="UserID")

    class Meta:
        db_table = "passenger_ride"
        unique_together = ("RideID", "UserID")


class Chatroom(models.Model):
    ChatRoomID = models.AutoField(primary_key=True)
    RideID = models.ForeignKey(Ride, on_delete=models.CASCADE, db_column="RideID", null=True, blank=True)
    TeamupID = models.ForeignKey(Teamup, on_delete=models.CASCADE, db_column="TeamupID", null=True, blank=True)

    class Meta:
        db_table = "chatroom"


class Chats(models.Model):
    ChatID = models.AutoField(primary_key=True)
    ChatRoomID = models.ForeignKey(Chatroom, on_delete=models.CASCADE, db_column="ChatRoomID")
    SenderID = models.ForeignKey(User, on_delete=models.CASCADE, db_column="SenderID")
    Message = models.TextField()
    Timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "chats"


class Rating(models.Model):
    RatingID = models.AutoField(primary_key=True)
    RideID = models.ForeignKey(Ride, on_delete=models.CASCADE, db_column="RideID")
    RaterID = models.ForeignKey(User, on_delete=models.CASCADE, db_column="RaterID")
    Score = models.IntegerField()
    Comments = models.TextField(null=True, blank=True)
    RatedDate = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "rating"

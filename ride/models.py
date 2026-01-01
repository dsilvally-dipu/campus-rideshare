


# INSERT INTO user (UserID, Name, Email, Password, Phone, Sex, Department, is_passenger, is_driver)
# VALUES
# (1, 'Alice', 'alice@example.com', 'pass123', '01711111111', 'F', 'CSE', 1, 1),
# (2, 'Bob', 'bob@example.com', 'pass123', '01722222222', 'M', 'EEE', 1, 1),
# (3, 'Charlie', 'charlie@example.com', 'pass123', '01733333333', 'M', 'BBA', 1, 1),
# (4, 'Diana', 'diana@example.com', 'pass123', '01744444444', 'F', 'CSE', 1, 0);

# -- Locations
# INSERT INTO location (Destination, BaseFare, PerKmFare, PerMinuteFare)
# VALUES
# ('Dhaka', 50, 10, 2),
# ('Chittagong', 80, 12, 3),
# ('Khulna', 70, 11, 2);

# -- Rides (RideID auto-increment)
# INSERT INTO ride (DriverID, DateTime, Destination, Status, VehicleType, AvailableSeats, Cancel_reason)
# VALUES
# (1, '2025-08-29 10:00:00', 1, 'Scheduled', 'Car', 3, NULL),
# (2, '2025-08-29 11:00:00', 2, 'Scheduled', 'Bike', 1, NULL),
# (3, '2025-08-29 12:00:00', 3, 'Scheduled', 'Car', 2, NULL),
# (1, '2025-08-28 09:00:00', 2, 'Ongoing', 'Car', 2, NULL),
# (2, '2025-08-28 10:30:00', 3, 'Ongoing', 'Bike', 1, NULL),
# (3, '2025-08-28 11:00:00', 1, 'Ongoing', 'Car', 3, NULL),
# (1, '2025-08-30 09:00:00', 3, 'Scheduled', 'Car', 2, NULL),
# (2, '2025-08-30 10:00:00', 1, 'Scheduled', 'Bike', 1, NULL),
# (3, '2025-08-30 11:00:00', 2, 'Scheduled', 'Car', 2, NULL),
# (1, '2025-08-30 12:00:00', 2, 'Scheduled', 'Car', 3, NULL);

# -- Passenger_Ride (who joined which ride)
# INSERT INTO passenger_ride (RideID, UserID)
# VALUES
# (1, 2),
# (1, 3),
# (2, 1),
# (3, 2),
# (4, 2),
# (5, 1),
# (6, 3),
# (7, 2),
# (8, 3),
# (9, 1);
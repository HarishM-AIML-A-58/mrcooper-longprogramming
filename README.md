## Movie Ticket Booking System

### Actors
- Customer
- Theatre Admin
- Payment Gateway
- External Notification System (Email/SMS)
- Seat Lock Timer

### Preconditions
- Theatre is already set up with screens, seat layout, and pricing.
- Movies are loaded with showtimes.
- Customer account exists, or guest checkout is allowed.

### Goal
Customer selects a movie and showtime and books seats.

### Main Flow
1. Customer searches movie by title, language, or date.
2. System shows available showtimes and theatres.
3. Customer selects one showtime.
4. System shows seat layout with availability and category.
5. Customer selects seats.
6. System locks selected seats for 10 minutes.
7. Customer proceeds to payment.
8. On successful payment, booking is confirmed.
9. E-ticket is generated with QR code.
10. Customer gets confirmation on email/SMS.

### Alternate Flows
- **A1:** Preferred seats not available -> suggest nearby or same-category seats.
- **A2:** Payment timeout -> seat lock expires, seats are released, and message is shown.
- **A3:** Group booking (6 or more seats) -> apply group discount.
- **A4:** Customer applies gift card -> validate and deduct from final amount.

### Exception Flows
- **E1:** Seat booked by someone else during booking (race condition) -> seat no longer available, ask customer to reselect.
- **E2:** Invalid coupon code -> show "coupon invalid/expired" error.
- **E3:** Show already started or cutoff reached (15 mins before show) -> reject booking.
- **E4:** Payment failed -> release seats and show retry option.
- **E5:** Ticket already cancelled -> show "cannot cancel already cancelled ticket" error.

### Post Conditions
- Booking record is created.
- Selected seats are marked as booked.
- E-ticket with QR code is generated.
- Revenue is logged.
- Seat inventory is updated.

### Non-Functional Notes (Basic)
- Seat selection screen should load in under 2 seconds.
- Seat lock operation should be atomic.
- System should handle high concurrent booking load.
- E-ticket should be generated quickly after payment.




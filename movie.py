from datetime import datetime, timedelta
import uuid


class Movie:
    def __init__(self, movie_id, title, genre, language, duration_mins):
        self.movie_id = movie_id
        self.title = title
        self.genre = genre
        self.language = language
        self.duration_mins = duration_mins
        self.showtimes = []

    def get_showtimes(self):
        return self.showtimes

    def is_available(self):
        return len(self.showtimes) > 0


class Seat:
    def __init__(self, seat_id, row, number, category):
        self.seat_id = seat_id
        self.row = row
        self.number = number
        self.category = category
        self.status = "AVAILABLE"  # AVAILABLE, LOCKED, BOOKED
        self.locked_by = None
        self.lock_expiry = None

    @staticmethod
    def category_price(category):
        price_map = {
            "Premium": 550,
            "Gold": 350,
            "Silver": 175,
            "Couple": 600,
        }
        return price_map.get(category, 200)

    def is_lock_active(self):
        return self.status == "LOCKED" and self.lock_expiry and datetime.now() < self.lock_expiry

    def release_if_expired(self):
        if self.status == "LOCKED" and self.lock_expiry and datetime.now() >= self.lock_expiry:
            self.status = "AVAILABLE"
            self.locked_by = None
            self.lock_expiry = None

    def lock(self, customer_id, lock_minutes=10):
        self.release_if_expired()
        if self.status == "BOOKED":
            return False, "Seat already booked"
        if self.status == "LOCKED" and self.locked_by != customer_id and self.is_lock_active():
            return False, "Seat no longer available"
        self.status = "LOCKED"
        self.locked_by = customer_id
        self.lock_expiry = datetime.now() + timedelta(minutes=lock_minutes)
        return True, "Seat locked"

    def release(self):
        self.status = "AVAILABLE"
        self.locked_by = None
        self.lock_expiry = None

    def book(self, customer_id):
        self.release_if_expired()
        if self.status == "BOOKED":
            return False, "Seat already booked"
        if self.status == "LOCKED" and self.locked_by != customer_id:
            return False, "Seat no longer available"
        self.status = "BOOKED"
        self.locked_by = customer_id
        self.lock_expiry = None
        return True, "Seat booked"


class Screen:
    def __init__(self, screen_id, name, seats):
        self.screen_id = screen_id
        self.name = name
        self.seats = seats

    def get_seat_map(self):
        data = []
        for seat in self.seats:
            seat.release_if_expired()
            data.append((seat.seat_id, seat.category, seat.status))
        return data

    def get_adjacent_alternative(self, wanted_category, count):
        available = []
        for seat in self.seats:
            seat.release_if_expired()
            if seat.status == "AVAILABLE" and seat.category == wanted_category:
                available.append(seat.seat_id)
            if len(available) >= count:
                break
        return available


class Showtime:
    def __init__(self, showtime_id, movie, screen, start_time, end_time):
        self.showtime_id = showtime_id
        self.movie = movie
        self.screen = screen
        self.start_time = start_time
        self.end_time = end_time
        movie.showtimes.append(self)

    def has_started(self):
        return datetime.now() >= self.start_time

    def is_cutoff_crossed(self):
        return datetime.now() >= (self.start_time - timedelta(minutes=15))

    def get_available_seats(self):
        available = []
        for seat in self.screen.seats:
            seat.release_if_expired()
            if seat.status == "AVAILABLE":
                available.append(seat)
        return available

    def is_full(self):
        return len(self.get_available_seats()) == 0


class PaymentGateway:
    def pay(self, amount, payment_mode, should_fail=False, timeout=False):
        if timeout:
            return False, "PAYMENT_TIMEOUT"
        if should_fail:
            return False, "PAYMENT_FAILED"
        return True, f"PAID_VIA_{payment_mode}"


class ETicket:
    def __init__(self, booking_id, seats, show_details):
        self.ticket_id = str(uuid.uuid4())[:8]
        self.booking_id = booking_id
        self.qr_code = "QR-" + self.ticket_id
        self.seats = seats
        self.show_details = show_details

    def generate(self):
        return {
            "ticket_id": self.ticket_id,
            "booking_id": self.booking_id,
            "qr_code": self.qr_code,
            "seats": self.seats,
            "show_details": self.show_details,
        }


class Booking:
    VALID_COUPONS = {"SAVE50": 50, "HALF100": 100}
    VALID_GIFT_CARDS = {"GIFT200": 200, "GIFT500": 500}

    def __init__(self, customer_id, showtime, seat_ids):
        self.booking_id = str(uuid.uuid4())[:10]
        self.customer_id = customer_id
        self.showtime = showtime
        self.seat_ids = seat_ids
        self.amount = 0
        self.status = "PENDING"
        self.ticket = None

    def _seat_objects(self):
        return [seat for seat in self.showtime.screen.seats if seat.seat_id in self.seat_ids]

    def lock_seats(self):
        if self.showtime.is_cutoff_crossed():
            return False, "Show already started / cutoff crossed"

        seats = self._seat_objects()
        if len(seats) != len(self.seat_ids):
            return False, "Invalid seat selection"

        for seat in seats:
            ok, msg = seat.lock(self.customer_id)
            if not ok:
                for s in seats:
                    if s.locked_by == self.customer_id and s.status == "LOCKED":
                        s.release()
                return False, msg
        return True, "Seats locked for 10 minutes"

    def _calculate_amount(self):
        total = 0
        for seat in self._seat_objects():
            total += Seat.category_price(seat.category)
        return total

    def _apply_group_discount(self, amount):
        if len(self.seat_ids) >= 6:
            return amount * 0.9
        return amount

    def _apply_coupon(self, amount, coupon_code):
        if not coupon_code:
            return amount, "No coupon"
        if coupon_code not in self.VALID_COUPONS:
            return None, "Coupon not valid or expired"
        return max(0, amount - self.VALID_COUPONS[coupon_code]), "Coupon applied"

    def _apply_gift_card(self, amount, gift_card):
        if not gift_card:
            return amount, "No gift card"
        if gift_card not in self.VALID_GIFT_CARDS:
            return amount, "Gift card invalid"
        return max(0, amount - self.VALID_GIFT_CARDS[gift_card]), "Gift card applied"

    def confirm(
        self,
        gateway,
        payment_mode="UPI",
        coupon_code=None,
        gift_card=None,
        payment_fail=False,
        payment_timeout=False,
    ):
        locked, msg = self.lock_seats()
        if not locked:
            return False, msg

        amount = self._calculate_amount()
        amount = self._apply_group_discount(amount)
        amount, coupon_msg = self._apply_coupon(amount, coupon_code)
        if amount is None:
            self.release_seats()
            return False, coupon_msg
        amount, _ = self._apply_gift_card(amount, gift_card)

        payment_ok, payment_status = gateway.pay(
            amount,
            payment_mode,
            should_fail=payment_fail,
            timeout=payment_timeout,
        )
        if not payment_ok:
            self.release_seats()
            if payment_status == "PAYMENT_TIMEOUT":
                return False, "Payment timed out; seats released"
            return False, "Payment failed; seats released"

        for seat in self._seat_objects():
            ok, book_msg = seat.book(self.customer_id)
            if not ok:
                self.release_seats()
                return False, book_msg

        self.amount = amount
        self.status = "CONFIRMED"
        self.ticket = self.generate_eticket()
        return True, "Booking confirmed"

    def release_seats(self):
        for seat in self._seat_objects():
            if seat.status == "LOCKED":
                seat.release()

    def cancel(self):
        if self.status == "CANCELLED":
            return False, "Cannot cancel an already cancelled ticket"
        if self.showtime.has_started():
            return False, "Cannot cancel after show started"
        self.status = "CANCELLED"
        return True, "Booking cancelled"

    def generate_eticket(self):
        show_details = {
            "movie": self.showtime.movie.title,
            "language": self.showtime.movie.language,
            "screen": self.showtime.screen.name,
            "start_time": self.showtime.start_time.isoformat(),
        }
        ticket = ETicket(self.booking_id, self.seat_ids, show_details)
        return ticket.generate()


def search_movies(movies, title=None, language=None, date=None):
    out = []
    for movie in movies:
        ok = True
        if title and title.lower() not in movie.title.lower():
            ok = False
        if language and language.lower() != movie.language.lower():
            ok = False
        if date:
            has_date = any(show.start_time.date() == date for show in movie.get_showtimes())
            if not has_date:
                ok = False
        if ok:
            out.append(movie)
    return out


if __name__ == "__main__":
    seats = []
    for idx in range(1, 21):
        if idx <= 4:
            category = "Premium"
        elif idx <= 10:
            category = "Gold"
        else:
            category = "Silver"
        seats.append(Seat(f"S{idx}", "A", idx, category))

    screen = Screen(1, "Screen-1", seats)
    movie = Movie(101, "ABC", "Action", "Tamil", 150)
    start = datetime.now() + timedelta(hours=2)
    show = Showtime(9001, movie, screen, start, start + timedelta(minutes=150))

    movies = [movie]
    found = search_movies(movies, title="AB", language="Tamil", date=start.date())
    print("Movies found:", [m.title for m in found])

    booking = Booking("CUST01", show, ["S5", "S6", "S7", "S8", "S9", "S10"])
    gateway = PaymentGateway()

    ok, msg = booking.confirm(
        gateway,
        payment_mode="UPI",
        coupon_code="SAVE50",
        gift_card="GIFT200",
    )
    print("Booking status:", ok, "|", msg)
    if ok:
        print("Amount paid:", booking.amount)
        print("Ticket:", booking.ticket)

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from django.http import HttpResponse
from datetime import datetime
from django.conf import settings
import os
from datetime import date
from reportlab.lib.units import inch


def generate_invoice(payment):
    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = (
        f'attachment; filename="Invoice_{payment.id}.pdf"'
    )

    c = canvas.Canvas(response, pagesize=A4)
    width, height = A4

    # ===== HEADER =====
    c.setFont("Helvetica-Bold", 22)
    c.drawString(50, height - 50, "LearnHub")

    c.setFont("Helvetica", 12)
    c.drawString(50, height - 75, "Invoice / Payment Receipt")

    c.line(50, height - 90, width - 50, height - 90)

    # ===== INVOICE INFO =====
    y = height - 130
    c.setFont("Helvetica", 11)

    c.drawString(50, y, f"Invoice ID: {payment.id}")
    y -= 18
    c.drawString(50, y, f"Date: {payment.created_at.strftime('%d %b %Y')}")
    y -= 30

    # ===== CUSTOMER =====
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "Billed To:")
    y -= 20

    c.setFont("Helvetica", 11)
    c.drawString(50, y, payment.user.username)
    y -= 16
    c.drawString(50, y, payment.user.email)
    y -= 30

    # ===== COURSE DETAILS =====
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "Course Details")
    y -= 20

    c.setFont("Helvetica", 11)
    c.drawString(50, y, f"Course Name: {payment.course.title}")
    y -= 16
    c.drawString(50, y, f"Amount Paid: ₹{payment.amount}")
    y -= 16
    c.drawString(50, y, f"Payment Status: {payment.status}")
    y -= 16

    payment_id = payment.razorpay_payment_id or "N/A"
    c.drawString(50, y, f"Payment ID: {payment_id}")
    y -= 40

    # ===== FOOTER =====
    c.line(50, y, width - 50, y)
    y -= 25

    c.setFont("Helvetica", 10)
    c.drawString(
        50,
        y,
        "Thank you for learning with LearnHub!"
    )

    c.showPage()
    c.save()

    return response




def generate_certificate(user, course):
    """
    Generates a PDF certificate and returns file path
    """

    cert_dir = os.path.join(settings.MEDIA_ROOT, "certificates")
    os.makedirs(cert_dir, exist_ok=True)

    filename = f"certificate_{user.id}_{course.id}.pdf"
    filepath = os.path.join(cert_dir, filename)

    c = canvas.Canvas(filepath, pagesize=A4)
    width, height = A4

    # Title
    c.setFont("Helvetica-Bold", 28)
    c.drawCentredString(width / 2, height - 150, "Certificate of Completion")

    # Body text
    c.setFont("Helvetica", 16)
    c.drawCentredString(
        width / 2,
        height - 230,
        "This is to certify that"
    )

    # Student name
    c.setFont("Helvetica-Bold", 22)
    c.drawCentredString(
        width / 2,
        height - 270,
        user.get_full_name() or user.username
    )

    # Course info
    c.setFont("Helvetica", 16)
    c.drawCentredString(
        width / 2,
        height - 320,
        "has successfully completed the course"
    )

    c.setFont("Helvetica-Bold", 20)
    c.drawCentredString(
        width / 2,
        height - 360,
        course.title
    )

    # Footer
    c.setFont("Helvetica", 12)
    c.drawString(50, 100, f"Date: {date.today().strftime('%d %B %Y')}")
    c.drawRightString(width - 50, 100, "LearnHub")

    c.showPage()
    c.save()

    return filepath
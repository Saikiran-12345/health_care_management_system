from flask import Blueprint, render_template, redirect, url_for, request, flash, session
from app.services.message_service import MessageService
from app.services.auth_service import AuthService
from app.utils.decorators import login_required
from app.models.user import User

messages_bp = Blueprint("messages", __name__, url_prefix="/messages")

@messages_bp.route("")
@login_required
def index():
    """Displays incoming message inbox folder."""
    service = MessageService()
    user_id = session.get("user_id")
    inbox = service.get_inbox_messages(user_id, status=None)
    
    return render_template(
        "messages/index.html",
        messages=inbox,
        folder="inbox"
    )

@messages_bp.route("/outbox")
@login_required
def outbox():
    """Displays sent message outbox folder."""
    service = MessageService()
    user_id = session.get("user_id")
    sent = service.get_outbox_messages(user_id)
    
    return render_template(
        "messages/index.html",
        messages=sent,
        folder="outbox"
    )

@messages_bp.route("/<int:message_id>")
@login_required
def detail(message_id):
    """Displays clinical message details and marks it read."""
    service = MessageService()
    user_id = session.get("user_id")
    
    # Mark read if recipient opens it
    msg, err = service.read_message(message_id, user_id)
    if not msg or (msg.sender_id != user_id and msg.recipient_id != user_id):
        flash("Message record not found or access unauthorized.", "danger")
        return redirect(url_for("messages.index"))

    return render_template("messages/detail.html", message=msg)

@messages_bp.route("/compose", methods=["GET", "POST"])
@login_required
def compose():
    """Sends a new internal staff message."""
    auth_service = AuthService()
    
    # Exclude current user from recipient selections
    user_id = session.get("user_id")
    users = auth_service.session.query(User).filter(User.id != user_id, User.status == "Active").all()

    if request.method == "POST":
        recipient_id = request.form.get("recipient_id", type=int)
        subject = request.form.get("subject")
        body = request.form.get("body")
        
        service = MessageService()
        msg, err = service.send_message(
            sender_id=user_id,
            recipient_id=recipient_id,
            subject=subject,
            body=body,
            user_id=user_id
        )
        
        if err:
            flash(err, "danger")
        else:
            flash("Message sent successfully.", "success")
            return redirect(url_for("messages.outbox"))

    return render_template("messages/compose.html", users=users)

@messages_bp.route("/<int:message_id>/archive", methods=["POST"])
@login_required
def archive(message_id):
    """Archives a message."""
    service = MessageService()
    user_id = session.get("user_id")
    success, err = service.archive_message(message_id, user_id)
    
    if success:
        flash("Message archived.", "success")
    else:
        flash(err, "danger")
    return redirect(url_for("messages.index"))

@messages_bp.route("/<int:message_id>/delete", methods=["POST"])
@login_required
def delete(message_id):
    """Deletes a message."""
    service = MessageService()
    user_id = session.get("user_id")
    success, err = service.delete_message(message_id, user_id)
    
    if success:
        flash("Message deleted.", "success")
    else:
        flash(err, "danger")
    return redirect(url_for("messages.index"))

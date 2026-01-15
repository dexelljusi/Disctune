from flask import Blueprint, render_template
from .decorators import login_required, role_required
from .models import UserActivity, User, Song
from flask import session, request, redirect, url_for, flash
from . import db

bp = Blueprint("main", __name__)

@bp.route("/")
def index():
    return render_template("home.html")

@bp.route("/dashboard")
@login_required
def dashboard():
    user_id = session['user_id']
    # Get user's songs
    user_songs = Song.query.filter_by(user_id=user_id).all()
    return render_template("dashboard.html", songs=user_songs)

@bp.route("/profile")
@login_required
def profile():
    user_id = session['user_id']
    user = User.query.get(user_id)
    return render_template("profile.html", user=user)

@bp.route("/activities")
@login_required
def activities():
    user_id = session['user_id']
    user_activities = UserActivity.query.filter_by(user_id=user_id).order_by(UserActivity.timestamp.desc()).all()
    return render_template("activities.html", activities=user_activities)

@bp.route("/admin", methods=["GET", "POST"])
@login_required
@role_required("admin")
def admin_area():
    if request.method == "POST":
        email = request.form["email"].lower()
        password = request.form["password"]
        role = request.form["role"]

        if User.query.filter_by(email=email).first():
            flash("Email already exists.", "warning")
        else:
            user = User(email=email, role=role)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            flash("User created successfully!", "success")

        return redirect(url_for("main.admin_area"))

    users = User.query.all()
    return render_template("admin/admin.html", users=users)

# Song CRUD Routes
@bp.route("/songs")
@login_required
def songs():
    user_id = session['user_id']
    user_songs = Song.query.filter_by(user_id=user_id).order_by(Song.created_at.desc()).all()
    return render_template("songs/songs.html", songs=user_songs)

@bp.route("/songs/add", methods=["GET", "POST"])
@login_required
def add_song():
    if request.method == "POST":
        song_name = request.form["song_name"]
        artist_name = request.form["artist_name"]
        genre = request.form["genre"]
        year_published = request.form["year_published"]
        user_id = session['user_id']

        # Validate year
        try:
            year_published = int(year_published)
            if year_published < 1900 or year_published > 2100:
                flash("Year must be between 1900 and 2100.", "warning")
                return redirect(url_for("main.add_song"))
        except ValueError:
            flash("Invalid year format.", "warning")
            return redirect(url_for("main.add_song"))

        # Create new song
        new_song = Song(
            song_name=song_name,
            artist_name=artist_name,
            genre=genre,
            year_published=year_published,
            user_id=user_id
        )
        
        db.session.add(new_song)
        db.session.commit()
        flash(f"Song '{song_name}' added successfully!", "success")
        return redirect(url_for("main.add_song"))

    # Get all songs for the current user
    user_id = session['user_id']
    songs = Song.query.filter_by(user_id=user_id).order_by(Song.created_at.desc()).all()
    return render_template("admin/admin.html", songs=songs)

@bp.route("/songs/edit/<int:id>", methods=["GET", "POST"])
@login_required
def edit_song(id):
    song = Song.query.get_or_404(id)
    user_id = session['user_id']
    
    # Check if user owns this song
    if song.user_id != user_id:
        flash("You don't have permission to edit this song.", "danger")
        return redirect(url_for("main.songs"))
    
    if request.method == "POST":
        song.song_name = request.form["song_name"]
        song.artist_name = request.form["artist_name"]
        song.genre = request.form["genre"]
        
        # Validate year
        try:
            year_published = int(request.form["year_published"])
            if year_published < 1900 or year_published > 2100:
                flash("Year must be between 1900 and 2100.", "warning")
                return redirect(url_for("main.edit_song", id=id))
            song.year_published = year_published
        except ValueError:
            flash("Invalid year format.", "warning")
            return redirect(url_for("main.edit_song", id=id))
        
        db.session.commit()
        flash(f"Song '{song.song_name}' updated successfully!", "success")
        return redirect(url_for("main.add_song"))
    
    return render_template("songs/edit_song.html", song=song)

@bp.route("/songs/delete/<int:id>", methods=["POST"])
@login_required
def delete_song(id):
    song = Song.query.get_or_404(id)
    user_id = session['user_id']
    
    # Check if user owns this song
    if song.user_id != user_id:
        flash("You don't have permission to delete this song.", "danger")
        return redirect(url_for("main.songs"))
    
    song_name = song.song_name
    db.session.delete(song)
    db.session.commit()
    flash(f"Song '{song_name}' deleted successfully!", "success")
    return redirect(url_for("main.add_song"))
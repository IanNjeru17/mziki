from main import db, create_app
from models import User, MusicUpload
from datetime import datetime, timezone

# Create the app context
app = create_app()

with app.app_context():
    # Clear and recreate all tables
    db.drop_all()
    db.create_all()

    # Create an approved admin user
    admin = User(
        email="admin@123.com",
        role="admin",
        is_approved=True
    )
    admin.set_password("1234567890")

    # Create an approved composer user
    composer = User(
        email="composer@example.com",
        role="composer",
        is_approved=True
    )
    composer.set_password("composerpass")

    db.session.add_all([admin, composer])
    db.session.commit()

    # Create a music upload by the composer
    music = MusicUpload(
        title="Symphony No. 5",
        composer_id=composer.id,
        pdf_file="symphony5.pdf",
        audio_file="symphony5.mp3",
        is_approved=True,
        created_at=datetime.now(timezone.utc)
    )

    db.session.add(music)
    db.session.commit()

    print("✅ Database seeded successfully.")

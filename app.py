import os, socket, uuid, logging
from flask import Flask, request, jsonify
from db import engine, SessionLocal
from models import Base, Hit
from sqlalchemy import func
import logging
import json

app = Flask(__name__)

logging.basicConfig(
    level=logging.INFO,
    format="%(message)s"
)

logger = logging.getLogger("be-app")

def log(event, status="success", **kwargs):
    log_entry = {
        "app": "backend",
        "instance": INSTANCE_NAME,
        "event": event,
        "status": status,
        **kwargs
    }
    logger.info(json.dumps(log_entry))


INSTANCE_NAME = os.getenv("INSTANCE_NAME", socket.gethostname())
APP_NAME = os.getenv("APP_NAME", "be-app")

@app.route("/api/init-db", methods=["POST"])
def init_db():
    Base.metadata.create_all(bind=engine)
    return {"status": "tables created"}

@app.route("/api/hit", methods=["POST"])
def hit():
    data = request.json
    session = SessionLocal()

    hit = Hit(
        user_name=data["user_name"],
        fe_instance=data["fe_instance"],
        be_instance=INSTANCE_NAME,
        client_ip=request.remote_addr,
        request_id=data["request_id"]
    )

    session.add(hit)
    session.commit()

    log(
        event="record_hit",
        request_id=data["request_id"],
        user=data["user_name"],
        fe_instance=data["fe_instance"],
        be_instance=INSTANCE_NAME,
        client_ip=request.remote_addr
    )

    return jsonify({
        "be_instance": INSTANCE_NAME,
        "request_id": data["request_id"]
    })

@app.route("/api/summary")
def summary():
    session = SessionLocal()

    try:
        total_hits = session.query(func.count(Hit.id)).scalar() or 0

        by_user_raw = session.query(
            Hit.user_name,
            func.count(Hit.id).label("count")
        ).group_by(Hit.user_name).all()

        by_pair_raw = session.query(
            Hit.fe_instance,
            Hit.be_instance,
            func.count(Hit.id).label("count")
        ).group_by(Hit.fe_instance, Hit.be_instance).all()

        by_user = [
            {
                "user_name": row.user_name,
                "count": row.count
            }
            for row in by_user_raw
        ]

        by_instance_pair = [
            {
                "fe_instance": row.fe_instance,
                "be_instance": row.be_instance,
                "count": row.count
            }
            for row in by_pair_raw
        ]

        log(
            event="summary_requested",
            request_id=request.headers.get("X-Request-ID", "N/A")
        )

        return jsonify({
            "total_hits": total_hits,
            "by_user": by_user,
            "by_instance_pair": by_instance_pair
        })

    except Exception as e:
        log(
            event="summary_failed",
            status="error",
            error=str(e)
        )
        return jsonify({"error": "summary failed"}), 500

@app.route("/api/entries")
def entries():
    session = SessionLocal()
    hits = session.query(Hit).order_by(Hit.timestamp.desc()).all()

    return jsonify([
        {
            "user": h.user_name,
            "fe": h.fe_instance,
            "be": h.be_instance,
            "ip": h.client_ip,
            "ts": str(h.timestamp),
            "req": h.request_id
        } for h in hits
    ])

@app.route("/health")
def health():
    log(event="health_check")
    return {"status": "ok"}

@app.route("/version")
def version():
    return {
        "app": APP_NAME,
        "instance": INSTANCE_NAME
    }

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)

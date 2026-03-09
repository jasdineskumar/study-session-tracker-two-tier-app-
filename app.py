import os
import logging
from datetime import datetime, date
from flask import Flask, render_template, request, redirect, url_for, jsonify, flash
from flask_mysqldb import MySQL

app = Flask(__name__)

app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'change-me-in-production')
app.config['MYSQL_HOST'] = os.environ.get('MYSQL_HOST', 'localhost')
app.config['MYSQL_USER'] = os.environ.get('MYSQL_USER', 'root')
app.config['MYSQL_PASSWORD'] = os.environ.get('MYSQL_PASSWORD', '')
app.config['MYSQL_DB'] = os.environ.get('MYSQL_DB', 'studytracker')

mysql = MySQL(app)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

_db_initialized = False


@app.before_request
def ensure_db():
    global _db_initialized
    if not _db_initialized:
        try:
            cur = mysql.connection.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS study_sessions (
                    id            INT UNSIGNED      NOT NULL AUTO_INCREMENT,
                    subject       VARCHAR(100)      NOT NULL,
                    topic         VARCHAR(200)      NOT NULL,
                    duration_mins SMALLINT UNSIGNED NOT NULL,
                    notes         TEXT              NULL,
                    session_date  DATE              NOT NULL,
                    created_at    TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (id),
                    INDEX idx_session_date (session_date),
                    INDEX idx_subject (subject)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            mysql.connection.commit()
            cur.close()
            _db_initialized = True
        except Exception as e:
            logger.error(f"DB init failed: {e}")


@app.route('/')
def index():
    sessions = []
    try:
        cur = mysql.connection.cursor()
        cur.execute(
            'SELECT id, subject, topic, duration_mins, notes, session_date '
            'FROM study_sessions ORDER BY session_date DESC, created_at DESC'
        )
        sessions = cur.fetchall()
        cur.close()
    except Exception as e:
        logger.error(f"Failed to fetch sessions: {e}")
        flash('Could not load sessions. Please try again.', 'error')
    return render_template('index.html', sessions=sessions, today=date.today().isoformat())


@app.route('/sessions', methods=['POST'])
def create_session():
    subject = request.form.get('subject', '').strip()
    topic = request.form.get('topic', '').strip()
    notes = request.form.get('notes', '').strip()
    duration_raw = request.form.get('duration_mins', '')
    session_date_raw = request.form.get('session_date', '')

    if not subject or len(subject) > 100:
        flash('Subject is required and must be 100 characters or fewer.', 'error')
        return redirect(url_for('index'))

    if not topic or len(topic) > 200:
        flash('Topic is required and must be 200 characters or fewer.', 'error')
        return redirect(url_for('index'))

    try:
        duration_mins = int(duration_raw)
        if not (1 <= duration_mins <= 480):
            raise ValueError
    except ValueError:
        flash('Duration must be a number between 1 and 480 minutes.', 'error')
        return redirect(url_for('index'))

    try:
        session_date = datetime.strptime(session_date_raw, '%Y-%m-%d').date()
    except ValueError:
        flash('Date is required and must be in YYYY-MM-DD format.', 'error')
        return redirect(url_for('index'))

    if notes and len(notes) > 1000:
        flash('Notes must be 1000 characters or fewer.', 'error')
        return redirect(url_for('index'))

    try:
        cur = mysql.connection.cursor()
        cur.execute(
            'INSERT INTO study_sessions (subject, topic, duration_mins, notes, session_date) '
            'VALUES (%s, %s, %s, %s, %s)',
            (subject, topic, duration_mins, notes or None, session_date)
        )
        mysql.connection.commit()
        cur.close()
        flash(f'Session logged: {subject} — {topic} for {duration_mins} min.', 'success')
    except Exception as e:
        logger.error(f"Failed to insert session: {e}")
        flash('Could not save session. Please try again.', 'error')

    return redirect(url_for('index'))


@app.route('/sessions/<int:session_id>', methods=['DELETE'])
def delete_session(session_id):
    try:
        cur = mysql.connection.cursor()
        cur.execute('DELETE FROM study_sessions WHERE id = %s', (session_id,))
        mysql.connection.commit()
        affected = cur.rowcount
        cur.close()
        if affected == 0:
            return jsonify({'error': 'Session not found'}), 404
        return jsonify({'deleted': True, 'id': session_id}), 200
    except Exception as e:
        logger.error(f"Failed to delete session {session_id}: {e}")
        return jsonify({'error': 'Could not delete session'}), 500


@app.route('/health')
def health():
    try:
        cur = mysql.connection.cursor()
        cur.execute('SELECT 1')
        cur.close()
        return jsonify({'status': 'ok', 'db': 'connected'}), 200
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return jsonify({'status': 'error', 'db': 'disconnected'}), 503


@app.route('/stats')
def stats():
    try:
        cur = mysql.connection.cursor()
        cur.execute(
            'SELECT COUNT(*) as total_sessions, COALESCE(SUM(duration_mins), 0) as total_mins '
            'FROM study_sessions'
        )
        row = cur.fetchone()
        total_sessions, total_mins = row[0], row[1]

        cur.execute(
            'SELECT subject, COUNT(*) as cnt FROM study_sessions '
            'GROUP BY subject ORDER BY cnt DESC LIMIT 5'
        )
        top_subjects = [{'subject': r[0], 'count': r[1]} for r in cur.fetchall()]
        cur.close()

        return jsonify({
            'total_sessions': total_sessions,
            'total_hours': round(int(total_mins) / 60, 1),
            'top_subjects': top_subjects,
        }), 200
    except Exception as e:
        logger.error(f"Stats query failed: {e}")
        return jsonify({'error': 'Could not load stats'}), 500


@app.errorhandler(404)
def not_found(_e):
    return jsonify({'error': 'Not found'}), 404


@app.errorhandler(500)
def server_error(e):
    logger.error(f"Server error: {e}")
    return jsonify({'error': 'Internal server error'}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=os.environ.get('FLASK_DEBUG', 'false').lower() == 'true')

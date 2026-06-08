from flask import Flask, render_template, request
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from flask import redirect, url_for
from flask import session, flash


app = Flask(__name__)
app.secret_key = "supersecretkey"


@app.route("/")
def home():
    return render_template("base.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        password = request.form.get("password")
        hashed_password = generate_password_hash(password)

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()

        cursor.execute("""
              INSERT INTO users (name, email, password)
              VALUES (?, ?, ?)
        """, (name, email, hashed_password))

        conn.commit()
        conn.close()


        print("New User: ")
        print(name, email, password)


    return render_template("register.html")


def init_db():
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT, 
        name TEXT,
        email TEXT,
        password TEXT,
        role TEXT DEFAULT 'student',
        bio TEXT,
        skils TEXT,
        gitbub TEXT,
        linkedin TEXT
    )
    """)


    cursor.execute("""
        CREATE TABLE IF NOT EXISTS opportunities (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        organisation TEXT NOT NULL,
        deadline TEXT NOT NULL,
        category TEXT NOT NULL,
        description TEXT,
        link TEXT,
        created_by INTEGER,
        status TEXT DEFAULT 'pending',          
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

        FOREIGN KEY (created_by)
        REFERENCES users(id)
                                                                   
     )
     """)
    
    cursor.execute("""
                   CREATE TABLE IF NOT EXISTS projects (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   tittle TEXT NOT NULL,
                  description TEXT NOT NULL,
                   skills_required TEXT,
                   github_link TEXT,
                   created_by INTEGER,
                   created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                   
                   FOREIGN KEY (created_by)
                   REFERENCES users(id)
                    ) """)
    
    cursor.execute("""
                   CREATE TABLE IF NOT EXISTS join_requests (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   project_id INTEGER,
                   user_id INTEGER,
                   message TEXT,
                   status TEXT DEFAULT 'pending',
                   created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                   FOREIGN KEY (project_id)
                   REFERENCES projects(id),
                   
                   FOREIGN KEY (user_id)
                   REFERENCES users(id)
                   )""")

    
    cursor.execute("""
                    CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sender_id INTEGER,
                    receiver_id INTEGER,
                    message TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (sender_id)
                    REFERENCES users(id),

                    FOREIGN KEY (receiver_id)
                    REFERENCES users(id)
                    )""")
    
     
    conn.commit()
    conn.close()

@app.route("/users")
def users():
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM users")
    all_users = cursor.fetchall()

    conn.close()

    #return str(all_users)
    return render_template("users.html", users=all_users)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
        user = cursor.fetchone()

        conn.close()

        if user:
            stored_password = user[3]

            if check_password_hash(stored_password, password):
                session["user_id"] = user[0]
                session["user_name"] = user[1]
                session["user_role"] = user[4]

                return redirect(url_for("dashboard"))

            else:
                return "incorrect password"

        else:
            return "user not found"

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/opportunities")
def opportunities():

    search = request.args.get("search")
    category = request.args.get("category")

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    query = """
            SELECT opportunities.*, users.name
            FROM opportunities
            JOIN users ON opportunities.created_by = users.id
            """
    
    params = []

    if search:
        query += " AND (title LIKE ? OR description LIKE ?)"
        params.extend([
            '%' + search + '%'
            '%' + search + '%'
        ])

    if category:
        query += " AND category = ?"
        params.append(category)

    query += " AND status = 'approved'"

    cursor.execute(query, params)

    all_opportunities = cursor.fetchall()

    conn.close()

    return render_template("opportunities.html", opportunities=all_opportunities)
    
@app.route("/add_apportunity", methods=["GET", "POST"])
def add_apportunity():

        if "user_id" not in session:
            flash("please login to add an opportunity")
            return redirect(url_for("login"))

        if request.method == "POST":

            title = request.form.get("title")
            organisation = request.form.get("organisation")
            deadline = request.form.get("deadline")
            category = request.form.get("category")
            description = request.form.get("description")
            link = request.form.get("link")

            conn = sqlite3.connect("database.db")
            cursor = conn.cursor()

            cursor.execute("""
            INSERT INTO opportunities (title, organisation, deadline, category, description, link, created_by)

            VALUES (?, ?, ?, ?, ?, ?)
            """, (title, organisation, deadline, category, description, link, session["user_id"]))


            conn.commit()
            conn.close()

            return redirect(url_for("opportunities"))

        return render_template("add_opportunity.html")    


@app.route("/my_opportunities")
def my_opportunities():

    if "user_id" not in session:
        flash("please login")
        return redirect(url_for("login"))
    
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
                   SELECT * FROM opportunities
                   WHERE created_by = ?
                   """, (session["user_id"],)
                   )
    
    my_opps = cursor.fetchall()

    conn.close()

    return render_template(
        "my_opportunities.html", opportunities=my_opps
    )


@app.route("/delete_opportunity/<int:id>")
def delete_opportunity(id):

    if "user_id" not in session:
        flash("please login")
        return redirect(url_for("login"))
    
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
                   DELETE FROM opportunities
                   WHERE id = ? AND created_by = ?
                   """, (id, session["user_id"])
                   )
    
    conn.commit()
    conn.close()

    return redirect(url_for("my_opportunities"))


@app.route("/edit_opportunity/<int:id>", methods=["GET", "POST"])
def edit_opportunity(id):

    if "user_id" not in session:
        flash("please login")
        return redirect(url_for("login"))
    
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    if request.method == "GET":

        cursor.execute("""
                       SELECT * FROM opportunities
                       WHERE id = ? AND created_by = ?
                       """, (id, session["user_id"])
                       )
        

        opp = cursor.fetchone()

        conn.close()

        return render_template("edit_opportunity.html", opp=opp)
    
    if request.mothod == "POST":

        title = request.form.get("title")
        organisation = request.form.get("organisation")
        deadline = request.form.get("deadline")
        category = request.form.get("category")
        description = request.form.get("description")
        link = request.form.get("link")

        cursor.execute("""
                       UPDATE opportunities
                       SET title = ?, organisation = ?, deadline = ?, category = ?, description = ?, link = ?
                       WHERE id = ? AND created_by = ?
                       """, (
                           title,
                           organisation,
                           deadline,
                           category,
                           description,
                           link,
                           id,
                           session["user_id"]
                       ))
        
        conn.commit()
        conn.close()

        return redirect(url_for("my_opportunities"))


@app.route("/dashboard")
def dashboard():

    if "user_id" in session:
        return render_template("dashboard.html", name=session["user_name"])
    
    else:
        flash("please login to access the dashboard")
        return redirect(url_for("login"))


@app.route ("/admin")
def admin():

    if "user_id" not in session:
        flash("please login to access the admin panel")
        return redirect(url_for("login"))
    
    if session["user_role"] != "admin":
        return "access denied"
    
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
                   SELECT opportunities.*, users.name
                   FROM opportunities
                   JOIN users
                   ON opportunities.created_by = users.id
                   WHERE status = 'pending'
                   """)
    
    all_opportunities = cursor.fetchall()

    conn.close()

    return render_template("admin.html", opportunities=all_opportunities)

@app.route("/approve_opportunity/<int:id>")
def aprove_opportunity(id):

    if "user_id" not in session:
        flash("please login")
        return redirect(url_for("login"))
    
    if session ["role"] != "admin":
        return "access denied"
    
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
                   UPDATE opportunities
                   SET status = 'approved'
                   WHERE id = ?
                   """, (id,))
    
    conn.commit()
    conn.close()

    return redirect(url_for("admin"))


@app.route("/reject_opportunity/<int:id>")
def reject_opportunity(id):

    if "user_id" not in session:
        flash("please login")
        return redirect(url_for("login"))
    
    if session ["user_role"] != "admin":
        return "access denied"
    
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
                   UPDATE opportunities
                   SET status = 'rejected'
                   WHERE id = ?
                   """, (id,))
    
    conn.commit()
    conn.close()

    return redirect(url_for("admin"))

@app.route("/profile")
def profile():

    if "user_id" not in session:
        flash("please login")
        return redirect(url_for("login"))
    
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
                   SELECT * FROM users
                   WHERE id = ?
                   """, (session["user_id"],))
    
    user = cursor.fetchone()
    
    conn.close()

    return render_template("profile.html", user=user)

@app.route("/edit_profile", methods=["GET", "POST"])
def edit_profile():

    if "user_id" not in session:
        flash("please login")
        return redirect(url_for("login"))
    
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    if request.method == "POST":

        bio = request.form.get("bio")
        skills = request.form.get("skills")
        github = request.form.get("github")
        linkedin = request.form.get("linkedin")

        cursor.execute("""
                       UPDATE users
                       SET bio = ?, skills = ?, github = ?, linkedin = ?
                       WHERE id = ?
                       """, (bio, skills, github, linkedin, session["user_id"]))
        
        conn.commit()
        conn.close()

        return render_template("edit_profile.html", user=user)
    





@app.route("/community")
def community():

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
                   SELECT id, name, role, bio, skills, github, linkedin
                   FROM users
                   """)
    
    users = cursor.fetchall()

    conn.close()

    return render_template("community.html", users=users)


@app.route("/user/<int:id>")
def public_profile(id):

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
                   SELECT id, name, role, bio, skills, github, linkedin
                   FROM users
                   WHERE id = ?
                   """, (id,))
    
    user = cursor.fetchone()

    conn.close()

    return render_template("public_profile.html", user=user)


@app.route("/projects")
def projects():

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
                   SELECT projects.*, users.name
                   FROM projects
                   JOIN users
                   ON projects.created_by = users.id
                   """)
    
    all_projects = cursor.fetchall()

    conn.close()

    return render_template("projects.html", projects=all_projects)


@app.route("/add_project", methods=["GET", "POST"])
def add_project():

    if "user_id" not in session:
        flash("please login to add a project")
        return redirect(url_for("login"))
    
    if request.method == "POST":

        title = request.form.get("title")
        description = request.form.get("description")
        skills_required = request.form.get("skills_required")
        github_link = request.form.get("github_link")

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()

        cursor.execute("""
                       INSERT INTO projects (title, description, skills required, github_link, created_by)
                       VALUES (?, ?, ?, ?, ?)
                       """, (title, description, skills_required, github_link, session["user_id"]
                             ))
        
        conn.commit()
        conn.close()

        return redirect(url_for("projects"))
    
    return render_template("add_project.html")



@app.route("/join_project/<int:id>", methods=["GET", "POST"])
def join_project(id):

    if "user_id" not in session:
        flash("please login")
        return redirect(url_for("login"))
    
    if request.method == "POST":

        message = request.form.get("message")

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()

        cursor.execute("""
                       INSERT INTO join requests (project_id, user_id, message)
                       VALUES (?, ?, ?)
                       """, (id, session["user_id"], message))
        
        conn.commit()
        conn.close()

        return redirect(url_for("projects"))
    
    return render_template("join_project.html", project_id=id)


@app.route("/project_requests")
def project_requests():

    if "user_id" not in session:
        flash("please login")
        return redirect(url_for("login"))
    
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
                   SELECT join_requests.*, users.name, projects.title
                   FROM join_requests
                   JOIN users
                   ON join_requests.user_id = users.id
                   JOIN projects
                   ON join_requests.project_id = projects.id
                   WHERE projects.created_by = ?
                   """, (session["user_id"],))
    
    requests = cursor.fetchall()
    conn.close()

    return render_template("project_requests.html", requests=requests)


@app.route("/accept_request/<int:id>")
def accept_request(id):

    if "user_id" not in session:
        return redirect(url_for("login"))
    
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
                  SELECT projects.created_by
                   FROM join_requests
                   JOIN projects
                   ON join_requests.project_id = projects.id
                   WHERE join_requests.id = ?
                   """, (id,))
    
    owner = cursor.fetchall()

    if owner[0] != session["user_id"]:
        conn.close()
        return "Access Dinied"
    
    cursor.execute("""
                   UPDATE join_requests
                   SET status = 'approved'
                   """, (id,))
    
    conn.commit()
    conn.close()

    return redirect(url_for("project_requests"))


    
@app.route("/reject_request/<int:id>")
def reject_request(id):

    if "user_id" not in session:
        return redirect(url_for("login"))
    
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
                   SELECT projects.created_by
                   FROM join_requests
                   JOIN projects
                   ON join_requests.project_id = projects.id
                   WHERE join_requests.id = ?
                   """, (id,))

    owner = cursor.fetchone()
    if owner[0] != session["user_id"]:

        conn.close()

        return "Access Denied"
    
    cursor.execute("""
                   UPDATE join_requests
                   SET status = 'rejected'
                   WHERE id = ?
                   """, (id,))
    
    conn.commit()
    conn.close()

    return redirect(url_for("project_requests"))


@app.route("/send_message/<int:id>", methods=["GET", "POST"])
def send_message(id):

    if "user_id" not in session:
        flash("please login")
        return redirect(url_for("login"))

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    if request.method == "POST":
        message = request.form.get("message")

        cursor.execute("""
                    INSERT INTO messages (
                    sender_id,
                    receiver_id,
                    message
                    )
                    VALUES (?, ?, ?)
                    """, (session["user_id"],
                    id,
                    message
                    ))

        conn.commit()
        conn.close()

        return redirect(url_for("inbox"))

    cursor.execute("""
                SELECT name
                FROM users
                WHERE id = ?
                """, (id,))

    user = cursor.fetchone()

    conn.close()

    return render_template("send_message.html", user=user, receiver_id=id)



@app.route("/inbox")
def inbox():

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
                SELECT messages.*, users.name
                FROM messages
                JOIN users
                ON messages.sender_id = users.id
                WHERE receiver_id = ?
                ORDER BY created_at DESC
                """, (session["user_id"],))

    messages = cursor.fetchall()

    conn.close()

    return render_template("inbox.html", messages=messages)


@app.route("/conversation/<int:id>")
def conversation(id):

    if "user_id" not in session:
        return redirect(url_for("login"))
    

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
    SELECT messages.*, users.name
    FROM messages
    JOIN users
    ON messages.sender_id = users.id
    WHERE
    (
        sender_id = ?
        AND receiver_id = ?
    )
    OR
    (
        sender_id = ?
        AND receiver_id = ?
    )
    ORDER BY created_at ASC
    """, (
        session["user_id"],
        id,

        id,
        session["user_id"]
    ))

    messages = cursor.fetchall()

    cursor.execute("""
    SELECT name
    FROM users
    WHERE id = ?
    """, (id,))

    other_user = cursor.fetchone()

    conn.close()

    return render_template(
        "conversation.html",
        messages=messages,
        other_user=other_user,
        receiver_id=id
    )









    
    



















if __name__ == "__main__":
    init_db()
    print(app.url_map)
    app.run(debug=True)



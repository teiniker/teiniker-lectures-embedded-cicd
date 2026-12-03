from flask import Flask, request, render_template_string
import sqlite3

app = Flask(__name__)

DATABASE = 'user.db'

PAGE = """
<!DOCTYPE html>
<html>
<head>
    <title>User Search</title>
    <style>
        body {
            font-family: Arial, Helvetica, sans-serif;
            margin: 2em;
            color: #333;
        }
        h1 {
            color: #2c3e50;
        }
        form {
            margin-bottom: 1.5em;
        }
        input[type="text"] {
            padding: 0.5em;
            border: 1px solid #ccc;
            border-radius: 4px;
            width: 220px;
        }
        input[type="submit"] {
            padding: 0.5em 1em;
            border: none;
            border-radius: 4px;
            background-color: #3498db;
            color: #fff;
            cursor: pointer;
        }
        input[type="submit"]:hover {
            background-color: #2980b9;
        }
        table {
            border-collapse: collapse;
            width: 100%;
            max-width: 700px;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.2);
        }
        th, td {
            padding: 0.6em 0.9em;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }
        th {
            background-color: #3498db;
            color: #fff;
        }
        tr:nth-child(even) {
            background-color: #f2f6fa;
        }
        tr:hover {
            background-color: #eaf2fb;
        }
        .not-found {
            color: #c0392b;
            font-weight: bold;
        }
    </style>
</head>
<body>
    <h1>User Search</h1>
    <form method="POST" action="/">
        <input type="text" name="username" placeholder="Enter username">
        <input type="submit" value="Search">
    </form>

    {% if searched %}
        {% if users %}
            <table>
                <tr><th>id</th><th>username</th><th>email</th></tr>
                {% for user in users %}
                    <tr>
                        <td>{{ user[0] }}</td>
                        <td>{{ user[1] }}</td>
                        <td>{{ user[2] }}</td>
                    </tr>
                {% endfor %}
            </table>
        {% else %}
            <p class="not-found">User not found</p>
        {% endif %}
    {% endif %}
</body>
</html>
"""


@app.route('/', methods=['GET', 'POST'])
def search():
    users = []
    searched = False

    if request.method == 'POST':
        searched = True
        username = request.form['username']
        sql = "SELECT id, username, email FROM users WHERE username = '" + username + "'"
        print(sql)

        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        cursor.execute(sql)
        users = cursor.fetchall()
        conn.close()

    return render_template_string(PAGE, users=users, searched=searched)


if __name__ == '__main__':
    app.run(port=8080, debug=True)

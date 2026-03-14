from flask import Flask, render_template, request, flash, redirect
import os
from invoice_engine import generate_all_invoices

app = Flask(__name__)
app.secret_key = "invoice_secret_key"

UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        if "excel" not in request.files:
            flash("No file uploaded")
            return redirect("/")

        excel_file = request.files["excel"]
        output_folder = request.form.get("output_folder", "").strip()

        if excel_file.filename == "":
            flash("No file selected")
            return redirect("/")

        if not output_folder:
            flash("Please enter output folder path")
            return redirect("/")

        temp_excel_path = os.path.join(UPLOAD_FOLDER, excel_file.filename)
        excel_file.save(temp_excel_path)

        try:
            count = generate_all_invoices(temp_excel_path, output_folder)
            flash(f"✅ {count} invoices generated successfully!")
            flash(f"📁 Saved in: {output_folder}")
        except Exception as e:
            flash(f"❌ Error: {str(e)}")

    return render_template("index.html")


if __name__ == "__main__":
    app.run(debug=True)
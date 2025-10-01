import tkinter as tk
from tkinter import messagebox


def submit_form():
    name = name_var.get("1.0", tk.END).strip()
    email = email_var.get()
    age = age_var.get()
    gender = gender_var.get()
    course = course_var.get()
    address = address_text.get("1.0", tk.END).strip()

    if not name or not email or not age or not gender or not course or not address:
        messagebox.showerror("Error", "Please fill all fields")
        return

    # Show admission details in a popup
    messagebox.showinfo(
        "Admission Form Submitted",
        f"--- Admission Details ---\n"
        f"Name: {name}\n"
        f"Email: {email}\n"
        f"Age: {age}\n"
        f"Gender: {gender}\n"
        f"Course: {course}\n"
        f"Address: {address}"
    )

    clear_form()


def clear_form():
    name_var.delete("1.0",tk.END)
    email_var.set("")
    age_var.set("")
    gender_var.set("")
    course_var.set("")
    address_text.delete("1.0", tk.END)


# Main window
root = tk.Tk()
root.title("Admission Form")
root.geometry("1000x800")

# Variables
name_var = tk.StringVar()
email_var = tk.StringVar()
age_var = tk.StringVar()
gender_var = tk.StringVar()
course_var = tk.StringVar()

# Labels & Inputs
tk.Label(root, text="Admission Form", font=("Sans", 20, "bold")).pack(pady=10)

form_frame = tk.Frame(root)
form_frame.pack(pady=10)

tk.Label(form_frame, text="Name:").grid(row=0, column=0, sticky="w", pady=5)
tk.Entry(form_frame, textvariable=name_var, width=30, bg="#cccccc").grid(row=0, column=1)
name_var=tk.Text(form_frame,width=100, height=30)

tk.Label(form_frame, text="Email:", height=2).grid(row=1, column=0, sticky="w", pady=5)
tk.Entry(form_frame, textvariable=email_var, width=30, bg="#cccccc").grid(row=1, column=1)

tk.Label(form_frame, text="Age:").grid(row=2, column=0, sticky="w", pady=5)
tk.Entry(form_frame, textvariable=age_var, width=30, bg="#cccccc").grid(row=2, column=1)

tk.Label(form_frame, text="Gender:").grid(row=3, column=0, sticky="w", pady=5)
tk.Radiobutton(form_frame, text="Male", variable=gender_var, value="Male").grid(row=3, column=1, sticky="w")
tk.Radiobutton(form_frame, text="Female", variable=gender_var, value="Female").grid(row=3, column=1, sticky="e")

tk.Label(form_frame, text="Course:", height=2).grid(row=4, column=0, sticky="w", pady=5)
courses = ["B.Tech", "B.Sc", "B.Com", "BA", "M.Tech", "MBA"]
tk.OptionMenu(form_frame, course_var, *courses).grid(row=4, column=1, sticky="w")

tk.Label(form_frame, text="Address:").grid(row=5, column=0, sticky="nw", pady=5)
address_text = tk.Text(form_frame, width=22, height=4,bg="#cccccc")
address_text.grid(row=5, column=1)

# Buttons
ctk.CTkButton(root, text="Submit", corner_radius=10, command=submit_form, bg="green", fg="white", width=15).pack(pady=10)
ctk.CTkButton(root, text="Clear", corner_radius=10, command=clear_form, bg="red", fg="white", width=15).pack()

root.mainloop()
import streamlit as st
import psycopg2
import psycopg2.extras
import pandas as pd
from datetime import datetime, date

# Streamlit app tittle

st.set_page_config(layout="wide")
st.title("📈Sales Intelligence Hub")
# Context Authorization Engine Check
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "user_info" not in st.session_state:
    st.session_state.user_info = {}

# PostgreSQL Native Driver Engine Mapper
def get_db_connection():
    try:
        conn = psycopg2.connect(
            host = "localhost",
            port = "5432",  # Default port for PostgreSQL
            database = "my_database",
            user = "postgres",
            password = "data123"
        )
        return conn
    except Exception as e:
        st.error(f"Database connection failed: {e}")
        return None

# User Authentication Function
def authenticate_user(username, password):
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        query = "SELECT * From users WHERE username = %s AND password = %s;"
        cursor. execute(query,(username, password))
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        return user
    return None

# Login page

if not st.session_state.logged_in:

    #st.title("🔐 Login to Sales Intelligence Hub")

    with st.form("login_form"):

        username_input=st.text_input("👤Username")

        password_input=st.text_input(
            "🔑Password",
            type="password"
        )

        submit_button=st.form_submit_button("🚀 Login")

        if submit_button:

            user=authenticate_user(
                username_input,
                password_input
            )

            if user:

                st.write("User fetched from database:")
                st.write(user)

                st.session_state.logged_in = True
                st.session_state.user_info = dict(user)

                st.success("🎉 Login successful!")

                st.rerun()

            else:

                st.error("Invalid username or password")
    st.stop()

# Logout Button

if st.sidebar.button("Logout"):

    st.session_state.logged_in = False
    st.session_state.user_info = {}

    st.success("👋 Logged out successfully!")

    st.rerun()

# Get Logged-in user details

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "user_info" not in st.session_state:
    st.session_state.user_info = {}

# SAFETY CHECK BEFORE USING USER INFO
if not st.session_state.logged_in:
    st.warning("Please login first")
    st.stop()

active_user = st.session_state.user_info.get('username', '')
role = st.session_state.user_info.get('role', '')
assigned_branch = st.session_state.user_info.get('branch_id', None)

# Sidebar

st.sidebar.title("📊 Dashboard Controls")

st.sidebar.write(f"👤 Logged in as: {active_user}")
st.sidebar.write(f"🛡️ Role: {role}")

Navigation_options = st.sidebar.radio("📂Select Module",
                    [
                         "📈KPI Analytic Dashboard",
                         "📝Publish Sales Order",
                        "💻SQL Console Workspace"
                    ])

# Load Branch Data

conn = get_db_connection()

if conn:
    cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    if role == "Super Admin":
        cursor.execute("SELECT * FROM branches ORDER BY branch_id")
    
    else:
        cursor.execute("SELECT * FROM branches WHERE branch_id = %s", (assigned_branch,))

    branches = cursor.fetchall()

    cursor.close()
    conn.close()

    branches_df = pd.DataFrame(branches)

else:
    st.stop()

# MODULE 1 - KPI Analytics Module

if Navigation_options == "📈KPI Analytic Dashboard":

    st.title("📈 KPI Analytic Dashboard")

    # Get branch scope
    if role == "Super Admin":
        branch_options = branches_df['branch_name'].tolist()
    else:
        branch_options = [branches_df['branch_name'].iloc[0]]

    # Load sales data
    conn = get_db_connection()
    sales_df = pd.DataFrame()

    if conn:

        if role == "Super Admin":

            query = """
            SELECT s.*, b.branch_name
            FROM customer_sales s
            JOIN branches b
            ON s.branch_id = b.branch_id
            """

            sales_df = pd.read_sql_query(
                query,
                conn
            )

        else:

            query = """
            SELECT s.*, b.branch_name
            FROM customer_sales s
            JOIN branches b
            ON s.branch_id = b.branch_id
            WHERE s.branch_id = %s
            """

            sales_df = pd.read_sql_query(
                query,
                conn,
                params=(int(assigned_branch),)
            )

        conn.close()

    # Continue only if data exists
    if not sales_df.empty:

        # Convert date column to datetime
        sales_df['date'] = pd.to_datetime(sales_df['date'])

        # FILTER CONTROLS
        
        st.subheader("🔍 Filter Controls")

        c1, c2, c3, c4 = st.columns(4)

        with c1:
            branch_filter = st.selectbox(
                "🏢 Branch",
                ["All"] + branch_options
            )

        with c2:
            product_filter = st.selectbox(
                "📦 Product",
                ["All"] + sales_df['product_name'].unique().tolist()
            )

        with c3:
            start_date = st.date_input(
                "📅 Start Date",
                value=sales_df['date'].min()
            )

        with c4:
            end_date = st.date_input(
                "📅 End Date",
                value=sales_df['date'].max()
            )
        # APPLY FILTERS
        
        filtered_df = sales_df.copy()

        # Branch filter
        if branch_filter != "All":
            filtered_df = filtered_df[
                filtered_df['branch_name'] == branch_filter
            ]

        # Product filter
        if product_filter != "All":
            filtered_df = filtered_df[
                filtered_df['product_name'] == product_filter
            ]

        # Date filter
        filtered_df = filtered_df[
            (filtered_df['date'] >= pd.to_datetime(start_date)) &
            (filtered_df['date'] <= pd.to_datetime(end_date))
        ]
        # KPI CARDS

        gross_sales = filtered_df['gross_sales'].sum()
        received_payments = filtered_df['received_amount'].sum()
        pending_payments = filtered_df['pending_amount'].sum()

        m1, m2, m3 = st.columns(3)
        st.subheader("Financial Summary")
        m1.metric(
            "💰 Gross Sales",
            f"₹{gross_sales:,.2f}"
        )

        m2.metric(
            "✅ Received Payments",
            f"₹{received_payments:,.2f}"
        )

        m3.metric(
            "⌛ Pending Payments",
            f"₹{pending_payments:,.2f}"
        )

        # SALES RECORDS
        st.subheader("📋 Sales Records")

        st.dataframe(
            filtered_df,
            width="stretch",
            hide_index=True
        )

    else:
        st.warning("⚠️ No sales records found.")

# MODULE 2 - Publish Sales Order
if Navigation_options == "📝Publish Sales Order":

    st.title("📊 Operations Record Creator")

    tab1, tab2 = st.tabs([
        "➕ Add New Sales Entry",
        "💳 Log Payment Split Details"
    ])

    # TAB 1 - SALES ENTRY
    
    with tab1:
        st.subheader("New Sale Generation")

        with st.form("sales_form"):

            col1, col2 = st.columns(2)

            with col1:
                branch_name = st.selectbox(
                    "Select Target Branch",
                    branches_df["branch_name"].tolist()
                )

                student_name = st.text_input("Student Name")
                mobile_number = st.text_input("Mobile Number")

            with col2:
                conn = get_db_connection()
                product_list = []

                if conn:
                    cur = conn.cursor()

                    cur.execute("""
                        SELECT DISTINCT product_name FROM customer_sales
                                ORDER BY product_name""")
                    
                    product_list = [row[0] for row in cur.fetchall()]

                    cur.close()
                    conn.close()
                
                product_name = st.selectbox(
                    "Select Product",
                    product_list
                )

                gross_sales = st.number_input(
                    "Gross Sales Amount (₹)",
                    min_value=0.0,
                    step=0.1
                )

                sale_date = st.date_input("Sale Date")

            submit = st.form_submit_button("Submit")

            if submit:
                try:
                    conn = get_db_connection()
                    cur = conn.cursor()

                    cur.execute("""
                        INSERT INTO customer_sales(
                            sale_id,
                            branch_id,
                            date,
                            name,
                            mobile_number,
                            product_name,
                            gross_sales,
                            received_amount,
                            status
                        )
                        VALUES(
                            (SELECT COALESCE(MAX(sale_id),0)+1 FROM customer_sales),
                            (SELECT branch_id FROM branches WHERE branch_name = %s),
                            %s,%s,%s,%s,%s,
                            0,
                            'Open'
                        )
                    """, (
                        branch_name,
                        sale_date,
                        student_name,
                        mobile_number,
                        product_name,
                        gross_sales
                    ))

                    conn.commit()
                    cur.close()
                    conn.close()

                    st.success("Sales record saved successfully!")

                except Exception as e:
                    st.error(f"Database Error: {e}")

    # TAB 2 - PAYMENT SPLIT

    with tab2:
        st.subheader("Post Payment Installment Split")

        conn = get_db_connection()
        sale_list = []

        if conn:
            cur = conn.cursor()
            cur.execute("SELECT sale_id FROM customer_sales WHERE status = 'Open'")
            sale_list = [row[0] for row in cur.fetchall()]
            cur.close()
            conn.close()

        with st.form("payment_split_form"):

            sale_id = st.selectbox(
                "Select Active Sale ID",
                sale_list
            )

            amount_paid = st.number_input(
                "Amount Paid (₹)",
                min_value=0.0,
                step=0.01,
                format="%.2f"
            )

            payment_method = st.selectbox(
                "Payment Method",
                ["Cash", "UPI", "Card"]
            )

            payment_date = st.date_input(
                "Payment Date",
                value=date.today()
            )

            submit2=st.form_submit_button("Submit Payment")

            if submit2:

                if amount_paid <= 0:
                    st.warning("Amount paid must be greater than 0.")
                else:
                    try:
                        conn = get_db_connection()
                        cur = conn.cursor()

                        # Fetch current sale values
                        cur.execute("""
                            SELECT gross_sales, received_amount
                            FROM customer_sales
                            WHERE sale_id = %s
                        """, (sale_id,))
                        row = cur.fetchone()

                        if row is None:
                            st.error("Sale ID not found.")
                            cur.close()
                            conn.close()
                        else:
                            # FIX: renamed variables — no longer shadow Tab 1's form_gross_sales
                            db_gross_sales = float(row[0])
                            db_received    = float(row[1])
                            new_received   = db_received + amount_paid

                            # 1. Insert payment record
                            cur.execute("""
                                INSERT INTO payment_splits (
                                    payment_id,
                                    sale_id,
                                    payment_date,
                                    amount_paid,
                                    payment_method
                                )
                                VALUES (
                                    (SELECT COALESCE(MAX(payment_id), 0) + 1 FROM payment_splits),
                                    %s, %s, %s, %s
                                )
                            """, (sale_id, payment_date, amount_paid, payment_method))

                        
                            # 2. Update sales record
                            cur.execute("""
                                UPDATE customer_sales
                                SET status = CASE
                                        WHEN received_amount >= gross_sales THEN 'Close'
                                        ELSE 'Open'
                                    END
                                WHERE sale_id = %s
                            """, (sale_id,))
                            
                            conn.commit()
                            cur.close()
                            conn.close()

                            if new_received >= db_gross_sales:
                                st.success("✅ Payment recorded. Sale marked as **Closed**.")
                            else:
                                remaining = db_gross_sales - new_received
                                st.success(f"✅ Payment recorded. Remaining balance: ₹{remaining:,.2f}")

                    except Exception as e:
                        if conn:
                            conn.rollback()
                        st.exception(e)


# MODULE 3 - Direct SQL Console Worksapce

if Navigation_options == "💻SQL Console Workspace":

    st.title("💻Live SQL Business Analytics Engine")

    st.write("Choose a predefined SQL query to analyze business data and generate insights.")

    query_options = {
        "1. Retrive all records from customer_sales":
        """
        Select * from customer_sales;
        """,

        "2. Retrieve all records from payment_splits":
        """
        Select * from payment_splits;
        """,

        "3. Display all sales with status = 'Open'":
        """
        Select * from customer_sales
        where status = Open;
        """,

        "4. Retrieve all sales belonging to Chennai branch":
        """
        select * from customer_sales
        where branch_id =(
        SELECT branch_id
            FROM branches
            WHERE branch_name='Chennai'
            );
            """,
        
        "5. Calculate total gross sales across all branches":
        """
        select sum(received_amount) as total_received_amount
        from customer_sales;
        """,
        
        "6.  Calculate total received amount across all sales":
        """
        select sum(received_amount) as total_received_amount
        from customer_sales;
        """,

        "7. Count total number of sales per branch":
        """
        select branch_id,count(*) as total_sales
        from customer_sales
        group by branch_id;
        """,

        "8. Find average gross sales":
        """
        select avg(gross_sales)as average_gross_sales
        from customer_sales;
        """,

        "9. Retrieve sales details along with the branch name":
        """
        select c.sale_id, c.name, c.product_name,c.gross_sales,b.branch_name
        from customer_sales c
        join branches b
        on c.branch_id = b.branch_id;
        """,

        "10. Retrieve sales details along with total payment received":
        """
        select c.sale_id, c.name, c.gross_sales, sum(p.amount_paid) as total_paid
        from customer_sales c
        join payment_splits p
        on c.sale_id = p.sale_id
        group by c.sale_id, c.name, c.gross_sales;
        """,

        "11. Branch-wise total gross sales":
        """
        select b.branch_name,sum(c.gross_sales) as tota_gross_sales
        from customer_sales c
        join branches b
        on c.branch_id = b.branch_id
        group by b.branch_name;
        """,

        "12. Display sales along with payment method used":
        """
        select c.sale_id, c.name, c.product_name, p.payment_method
        from customer_sales c
        join payment_splits p
        on c.sale_id = p.sale_id;
        """,

        "13. Find sales where pending amount > 5000":
        """
        select * from customer_sales where pending_amount > 5000;   
        """,

        "14. Retrieve top 3 highest gross sales":
        """
        select * from customer_sales 
        order by gross_sales desc
        limit 3;
        """,

        "15. Find the branch with highest total gross sales":
        """
        select b.branch_name, sum(c.gross_sales) as total_sales
        from customer_sales c
        join branches b
        on c.branch_id = b.branch_id
        group by b.branch_name
        order by total_sales desc
        limit 1;
        """,

        "16. Payment method-wise total collection":
        """
        select payment_method, sum(amount_paid) as total_collection
        from payment_splits
        group by payment_method;
        """
    }

    selected_query = st.selectbox(
        "Choose Target Predefined Business Query",
        list(query_options.keys())
    )

    sql_query = query_options[selected_query]

    st.subheader("Query Specification Text Area")
    st.code (sql_query, language="sql")

    if st.button("Execute Selected Business Query"):

        try:
            conn=get_db_connection()

            result_df = pd.read_sql_query(
                sql_query,
                conn
            )

            conn.close()

            st.success("Query executed successfully!")

            st.dataframe(
                result_df,
                use_container_width = True
            )

        except Exception as e:
            st. error(f"Database Error: {e}")

    
    
    

    
       

       
    
       
    

    
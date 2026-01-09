import streamlit as st
import pandas as pd
import json
import os
from datetime import datetime
from pathlib import Path
import plotly.express as px
from streamlit_tags import st_tags
import warnings
warnings.filterwarnings('ignore')

# Page configuration
st.set_page_config(
    page_title="Product Inventory Manager",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1E3A8A;
        text-align: center;
        padding: 1rem;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 2rem;
    }
    .highlight-box {
        background-color: #f0f8ff;
        padding: 1rem;
        border-radius: 10px;
        border-left: 5px solid #1E3A8A;
        margin: 1rem 0;
    }
    .transaction-add {
        background-color: #d4edda !important;
        border-left: 5px solid #28a745 !important;
    }
    .transaction-remove {
        background-color: #f8d7da !important;
        border-left: 5px solid #dc3545 !important;
    }
    .total-amount {
        background-color: #fff3cd !important;
        font-weight: bold;
        border-left: 5px solid #ffc107 !important;
    }
    .date-highlight {
        background-color: #e7f3ff !important;
        border-left: 5px solid #007bff !important;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 24px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        white-space: pre-wrap;
        background-color: #f1f5f9;
        border-radius: 5px 5px 0px 0px;
        gap: 1px;
        padding-top: 10px;
        padding-bottom: 10px;
    }
</style>
""", unsafe_allow_html=True)

class ProductManager:
    def __init__(self):
        self.data_dir = Path("data")
        self.data_dir.mkdir(exist_ok=True)
        self.products_file = self.data_dir / "products.json"
        self.transactions_file = self.data_dir / "transactions.json"
        self.load_data()
    
    def load_data(self):
        """Load products and transactions from JSON files"""
        if self.products_file.exists():
            with open(self.products_file, 'r') as f:
                self.products = json.load(f)
        else:
            self.products = []
        
        if self.transactions_file.exists():
            with open(self.transactions_file, 'r') as f:
                self.transactions = json.load(f)
        else:
            self.transactions = []
    
    def save_data(self):
        """Save products and transactions to JSON files"""
        with open(self.products_file, 'w') as f:
            json.dump(self.products, f, indent=2)
        with open(self.transactions_file, 'w') as f:
            json.dump(self.transactions, f, indent=2)
    
    def add_product(self, name, cartons, pieces_per_carton, price_per_piece):
        """Add a new product to inventory"""
        product_id = f"PROD{len(self.products)+1:04d}"
        total_pieces = cartons * pieces_per_carton
        product = {
            "id": product_id,
            "name": name,
            "cartons": cartons,
            "pieces_per_carton": pieces_per_carton,
            "total_pieces": total_pieces,
            "price_per_piece": price_per_piece,
            "total_value": total_pieces * price_per_piece,
            "created_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        self.products.append(product)
        self.save_data()
        return product_id
    
    def update_quantity(self, product_id, cartons_change, pieces_change, action):
        """Add or remove quantity from a product"""
        for product in self.products:
            if product["id"] == product_id:
                old_cartons = product["cartons"]
                old_pieces = product["total_pieces"]
                
                # Calculate new quantity
                if action == "add":
                    product["cartons"] += cartons_change
                    pieces_to_add = (cartons_change * product["pieces_per_carton"]) + pieces_change
                    product["total_pieces"] += pieces_to_add
                else:  # remove
                    product["cartons"] = max(0, product["cartons"] - cartons_change)
                    pieces_to_remove = (cartons_change * product["pieces_per_carton"]) + pieces_change
                    product["total_pieces"] = max(0, product["total_pieces"] - pieces_to_remove)
                
                # Update product values
                product["total_value"] = product["total_pieces"] * product["price_per_piece"]
                product["last_updated"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                
                # Record transaction
                transaction = {
                    "id": f"TRX{len(self.transactions)+1:06d}",
                    "product_id": product_id,
                    "product_name": product["name"],
                    "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "action": action,
                    "cartons_change": cartons_change,
                    "pieces_change": pieces_change,
                    "total_pieces_change": pieces_to_add if action == "add" else -pieces_to_remove,
                    "old_cartons": old_cartons,
                    "new_cartons": product["cartons"],
                    "old_pieces": old_pieces,
                    "new_pieces": product["total_pieces"],
                    "price_per_piece": product["price_per_piece"],
                    "total_value_change": abs(product["total_value"] - (old_pieces * product["price_per_piece"])),
                    "user": st.session_state.get("current_user", "Admin")
                }
                self.transactions.append(transaction)
                
                self.save_data()
                return True
        return False
    
    def search_products(self, query):
        """Search products by name or ID"""
        results = []
        query = query.lower()
        for product in self.products:
            if (query in product["name"].lower() or 
                query in product["id"].lower()):
                results.append(product)
        return results
    
    def search_transactions(self, query):
        """Search transactions by product name, ID, or date"""
        results = []
        query = query.lower()
        for transaction in self.transactions:
            if (query in transaction["product_name"].lower() or 
                query in transaction["product_id"].lower() or
                query in transaction["date"].lower()):
                results.append(transaction)
        return results

def main():
    st.markdown('<h1 class="main-header">📦 Product Inventory Management System</h1>', unsafe_allow_html=True)
    
    # Initialize session state
    if 'product_manager' not in st.session_state:
        st.session_state.product_manager = ProductManager()
    if 'current_user' not in st.session_state:
        st.session_state.current_user = "Admin"
    
    pm = st.session_state.product_manager
    
    # Sidebar
    with st.sidebar:
        st.image("📊", width=100)
        st.markdown("### Navigation")
        
        # User info
        st.markdown("---")
        st.markdown(f"**👤 User:** {st.session_state.current_user}")
        
        # Quick stats
        st.markdown("---")
        st.markdown("### 📊 Quick Stats")
        total_products = len(pm.products)
        total_value = sum(p['total_value'] for p in pm.products)
        total_transactions = len(pm.transactions)
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Products", total_products)
        with col2:
            st.metric("Transactions", total_transactions)
        
        st.metric("Total Inventory Value", f"₹{total_value:,.2f}")
        
        # Data management
        st.markdown("---")
        st.markdown("### 💾 Data Management")
        if st.button("Export Data"):
            export_data(pm)
        if st.button("Clear All Data"):
            if st.checkbox("I understand this will delete all data"):
                if st.button("Confirm Delete"):
                    pm.products = []
                    pm.transactions = []
                    pm.save_data()
                    st.success("All data cleared!")
                    st.rerun()
    
    # Main content with tabs
    tab1, tab2, tab3, tab4 = st.tabs([
        "🏠 Dashboard", 
        "➕ Add Products", 
        "📋 Product List", 
        "📊 Transactions"
    ])
    
    with tab1:  # Dashboard
        st.markdown("## 📈 Inventory Overview")
        
        if pm.products:
            # Create summary DataFrame
            df_products = pd.DataFrame(pm.products)
            df_transactions = pd.DataFrame(pm.transactions)
            
            # Metrics row
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Products", len(pm.products))
            with col2:
                total_pieces = sum(p['total_pieces'] for p in pm.products)
                st.metric("Total Pieces", f"{total_pieces:,}")
            with col3:
                avg_price = df_products['price_per_piece'].mean()
                st.metric("Avg Price per Piece", f"₹{avg_price:.2f}")
            with col4:
                recent_transactions = len([t for t in pm.transactions 
                                         if datetime.strptime(t['date'], '%Y-%m-%d %H:%M:%S').date() == datetime.now().date()])
                st.metric("Today's Transactions", recent_transactions)
            
            # Charts
            col1, col2 = st.columns(2)
            
            with col1:
                if not df_products.empty:
                    # Top 10 products by value
                    top_products = df_products.nlargest(10, 'total_value')
                    fig1 = px.bar(top_products, x='name', y='total_value',
                                 title='Top 10 Products by Inventory Value',
                                 color='total_value',
                                 color_continuous_scale='viridis')
                    fig1.update_layout(xaxis_title="Product", yaxis_title="Total Value (₹)")
                    st.plotly_chart(fig1, use_container_width=True)
            
            with col2:
                if not df_transactions.empty:
                    # Transaction trends
                    df_transactions['date_only'] = pd.to_datetime(df_transactions['date']).dt.date
                    daily_transactions = df_transactions.groupby('date_only').size().reset_index(name='count')
                    daily_transactions = daily_transactions.tail(30)  # Last 30 days
                    
                    fig2 = px.line(daily_transactions, x='date_only', y='count',
                                  title='Transactions Trend (Last 30 Days)',
                                  markers=True)
                    fig2.update_layout(xaxis_title="Date", yaxis_title="Number of Transactions")
                    st.plotly_chart(fig2, use_container_width=True)
            
            # Low stock alert
            st.markdown("### ⚠️ Low Stock Alert")
            low_stock = [p for p in pm.products if p['total_pieces'] < 100]
            if low_stock:
                for product in low_stock[:5]:  # Show top 5
                    st.warning(f"{product['name']} - Only {product['total_pieces']} pieces left!")
            else:
                st.success("All products have sufficient stock!")
                
        else:
            st.info("No products in inventory. Add products to see the dashboard.")
    
    with tab2:  # Add Products
        st.markdown("## ➕ Add New Product")
        
        with st.form("add_product_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                product_name = st.text_input("Product Name", placeholder="Enter product name")
                cartons = st.number_input("Number of Cartons", min_value=0, step=1)
            
            with col2:
                pieces_per_carton = st.number_input("Pieces per Carton", min_value=1, step=1)
                price_per_piece = st.number_input("Price per Piece (₹)", min_value=0.0, step=0.01)
            
            # Calculate and show preview
            if cartons > 0 and pieces_per_carton > 0:
                total_pieces = cartons * pieces_per_carton
                total_value = total_pieces * price_per_piece
                
                st.markdown("### Preview")
                preview_col1, preview_col2, preview_col3 = st.columns(3)
                with preview_col1:
                    st.metric("Total Pieces", f"{total_pieces:,}")
                with preview_col2:
                    st.metric("Total Cartons", f"{cartons:,}")
                with preview_col3:
                    st.metric("Total Value", f"₹{total_value:,.2f}")
            
            submitted = st.form_submit_button("Add Product", use_container_width=True)
            
            if submitted:
                if product_name and price_per_piece >= 0:
                    product_id = pm.add_product(product_name, cartons, pieces_per_carton, price_per_piece)
                    st.success(f"✅ Product '{product_name}' added successfully! Product ID: {product_id}")
                    st.rerun()
                else:
                    st.error("Please fill in all required fields!")
    
    with tab3:  # Product List
        st.markdown("## 📋 Product Inventory")
        
        # Search and filter
        col1, col2 = st.columns([3, 1])
        with col1:
            search_query = st.text_input("🔍 Search Products", placeholder="Search by name or product ID...")
        with col2:
            sort_option = st.selectbox("Sort by", ["Name", "Total Value", "Quantity", "Last Updated"])
        
        # Display products
        if search_query:
            products_to_display = pm.search_products(search_query)
            if not products_to_display:
                st.info("No products found matching your search.")
        else:
            products_to_display = pm.products
        
        # Sort products
        if products_to_display:
            reverse = sort_option in ["Total Value", "Quantity", "Last Updated"]
            if sort_option == "Name":
                products_to_display.sort(key=lambda x: x['name'])
            elif sort_option == "Total Value":
                products_to_display.sort(key=lambda x: x['total_value'], reverse=True)
            elif sort_option == "Quantity":
                products_to_display.sort(key=lambda x: x['total_pieces'], reverse=True)
            elif sort_option == "Last Updated":
                products_to_display.sort(key=lambda x: x['last_updated'], reverse=True)
        
        # Product cards
        for product in products_to_display:
            with st.expander(f"**{product['name']}** (ID: {product['id']})", expanded=False):
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric("Cartons", product['cartons'])
                    st.metric("Pieces/Carton", product['pieces_per_carton'])
                
                with col2:
                    st.metric("Total Pieces", f"{product['total_pieces']:,}")
                    st.metric("Stock Value", f"₹{product['total_value']:,.2f}")
                
                with col3:
                    st.metric("Price/Piece", f"₹{product['price_per_piece']:.2f}")
                    st.caption(f"Last Updated: {product['last_updated']}")
                
                with col4:
                    # Quantity adjustment form
                    with st.form(f"adjust_{product['id']}"):
                        st.write("**Adjust Quantity**")
                        adj_col1, adj_col2 = st.columns(2)
                        with adj_col1:
                            cartons_change = st.number_input("Cartons", min_value=0, step=1, key=f"cartons_{product['id']}")
                        with adj_col2:
                            pieces_change = st.number_input("Pieces", min_value=0, step=1, key=f"pieces_{product['id']}")
                        
                        action_col1, action_col2 = st.columns(2)
                        with action_col1:
                            add_btn = st.form_submit_button("➕ Add", use_container_width=True)
                        with action_col2:
                            remove_btn = st.form_submit_button("➖ Remove", use_container_width=True)
                        
                        if add_btn:
                            if cartons_change > 0 or pieces_change > 0:
                                pm.update_quantity(product['id'], cartons_change, pieces_change, "add")
                                st.success(f"Added {cartons_change} cartons and {pieces_change} pieces")
                                st.rerun()
                        
                        if remove_btn:
                            if cartons_change > 0 or pieces_change > 0:
                                pm.update_quantity(product['id'], cartons_change, pieces_change, "remove")
                                st.success(f"Removed {cartons_change} cartons and {pieces_change} pieces")
                                st.rerun()
        
        # Summary statistics
        if products_to_display:
            st.markdown("---")
            total_value = sum(p['total_value'] for p in products_to_display)
            total_pieces = sum(p['total_pieces'] for p in products_to_display)
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.markdown(f"**Total Products Displayed:** {len(products_to_display)}")
            with col2:
                st.markdown(f"**Total Pieces:** {total_pieces:,}")
            with col3:
                st.markdown(f"**Total Value:** ₹{total_value:,.2f}")
    
    with tab4:  # Transactions
        st.markdown("## 📊 Transaction History")
        
        # Search transactions
        trans_search = st.text_input("🔍 Search Transactions", placeholder="Search by product name, ID, or date...")
        
        if trans_search:
            transactions_to_display = pm.search_transactions(trans_search)
        else:
            transactions_to_display = pm.transactions
        
        # Sort transactions by date (newest first)
        transactions_to_display.sort(key=lambda x: x['date'], reverse=True)
        
        if transactions_to_display:
            # Convert to DataFrame for display
            df_transactions = pd.DataFrame(transactions_to_display)
            
            # Keep only relevant columns for display
            display_df = df_transactions[[
                'date', 'product_name', 'action', 'cartons_change', 
                'pieces_change', 'total_pieces_change', 'total_value_change', 'user'
            ]].copy()
            
            # Rename columns for better display
            display_df.columns = ['Date', 'Product', 'Action', 'Cartons Δ', 
                                 'Pieces Δ', 'Total Pieces Δ', 'Value Δ (₹)', 'User']
            
            # Format the display
            display_df['Action'] = display_df['Action'].str.upper()
            
            # Apply styling based on conditions
            def style_transaction(row):
                styles = []
                if row['Action'] == 'ADD':
                    styles.append('background-color: #d4edda')
                else:
                    styles.append('background-color: #f8d7da')
                
                # Highlight total amount column
                if row['Value Δ (₹)'] > 1000:
                    styles.append('font-weight: bold; color: #d35400')
                
                return styles
            
            # Display the dataframe
            st.dataframe(
                display_df.style.apply(style_transaction, axis=1),
                use_container_width=True,
                height=600
            )
            
            # Summary statistics
            st.markdown("---")
            col1, col2, col3, col4 = st.columns(4)
            
            total_added = sum(t['total_pieces_change'] for t in transactions_to_display if t['action'] == 'add')
            total_removed = sum(abs(t['total_pieces_change']) for t in transactions_to_display if t['action'] == 'remove')
            net_change = total_added - total_removed
            
            with col1:
                st.metric("Total Transactions", len(transactions_to_display))
            with col2:
                st.metric("Pieces Added", f"{total_added:,}")
            with col3:
                st.metric("Pieces Removed", f"{total_removed:,}")
            with col4:
                st.metric("Net Change", f"{net_change:,}", 
                         delta_color="normal" if net_change >= 0 else "inverse")
            
            # Export option
            if st.button("Export Transactions to CSV"):
                csv = display_df.to_csv(index=False)
                st.download_button(
                    label="Download CSV",
                    data=csv,
                    file_name=f"transactions_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )
        else:
            st.info("No transactions found.")

def export_data(pm):
    """Export data to CSV files"""
    # Export products
    if pm.products:
        df_products = pd.DataFrame(pm.products)
        products_csv = df_products.to_csv(index=False)
        
        st.download_button(
            label="Download Products CSV",
            data=products_csv,
            file_name=f"products_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )
    
    # Export transactions
    if pm.transactions:
        df_transactions = pd.DataFrame(pm.transactions)
        transactions_csv = df_transactions.to_csv(index=False)
        
        st.download_button(
            label="Download Transactions CSV",
            data=transactions_csv,
            file_name=f"transactions_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )

if __name__ == "__main__":
    main()
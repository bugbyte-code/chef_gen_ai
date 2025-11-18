
import streamlit as st
import random
from queue import Queue
from heapq import heappush, heappop
import pandas as pd
import io

# ----------------- TRIE IMPLEMENTATION FOR AUTOCOMPLETE -----------------
class TrieNode:
    def __init__(self):
        self.children = {}
        self.is_end = False

class Trie:
    def __init__(self):
        self.root = TrieNode()
    
    def insert(self, word):
        node = self.root
        for ch in word:
            if ch not in node.children:
                node.children[ch] = TrieNode()
            node = node.children[ch]
        node.is_end = True
    
    def autocomplete(self, prefix, limit=10):
        node = self.root
        for ch in prefix:
            if ch in node.children:
                node = node.children[ch]
            else:
                return []
        return self._dfs(node, prefix, limit)
    
    def _dfs(self, node, prefix, limit):
        results = []
        if node.is_end:
            results.append(prefix)
        for ch, child in node.children.items():
            if len(results) >= limit:
                break
            results.extend(self._dfs(child, prefix + ch, limit - len(results)))
            if len(results) >= limit:
                break
        return results

# ----------------- INGREDIENT DATA -----------------
GRAINS = ["rice", "oats", "quinoa", "bread", "pasta", "noodles", "millet", "corn"]
PROTEINS = ["egg", "eggs", "chicken", "fish", "beans", "lentils", "paneer", "tofu"]
VEGGIES = ["tomato", "onion", "spinach", "carrot", "broccoli", "capsicum", "peas", "cabbage"]
FRUITS = ["banana", "apple", "berries", "mango", "orange"]
DAIRY = ["milk", "yogurt", "cheese", "butter"]
HEALTHY_EXTRAS = ["olive oil", "garlic", "ginger", "lemon", "honey", "turmeric"]

ALL_INGREDIENTS = GRAINS + PROTEINS + VEGGIES + FRUITS + DAIRY + HEALTHY_EXTRAS

ingredient_info = {}
for grain in GRAINS: ingredient_info[grain] = {"type": "grain", "healthy": True}
for protein in PROTEINS: ingredient_info[protein] = {"type": "protein", "healthy": True}
for veg in VEGGIES: ingredient_info[veg] = {"type": "vegetable", "healthy": True}
for fruit in FRUITS: ingredient_info[fruit] = {"type": "fruit", "healthy": True}
for dairy in DAIRY: ingredient_info[dairy] = {"type": "dairy", "healthy": dairy in ["milk", "yogurt"]}
for extra in HEALTHY_EXTRAS: ingredient_info[extra] = {"type": "extra", "healthy": True}

substitutions = {
    "milk": ["almond milk", "soy milk", "oat milk"],
    "butter": ["olive oil", "coconut oil"],
    "chicken": ["tofu", "tempeh"],
    "egg": ["flaxseed meal", "chia seeds", "banana (mashed)"],
    "rice": ["quinoa", "cauliflower rice"],
    "pasta": ["zucchini noodles", "spaghetti squash"],
    "olive oil": ["avocado oil", "coconut oil"]
}

# ----------------- INGREDIENT GRAPH -----------------
ingredient_graph = {ing: set(substitutions.get(ing, [])) for ing in ALL_INGREDIENTS}

def get_substitute(ingredient):
    return list(ingredient_graph.get(ingredient, []))

# ----------------- AUTOCOMPLETE TRIE -----------------
trie = Trie()
for ing in sorted(ALL_INGREDIENTS):
    trie.insert(ing)

# ----------------- RECIPE GENERATOR -----------------
def filter_known(ingredients):
    known, unknown = [], []
    for i in ingredients:
        if i in ALL_INGREDIENTS:
            known.append(i)
        else:
            unknown.append(i)
    return known, unknown


def generate_dish_name(ingredients):
    main = ingredients[0].capitalize() if ingredients else "Fusion"
    flavor_word = random.choice(["Spicy", "Savory", "Garlic", "Herbed", "Fusion", "Zesty"])
    return f"{flavor_word} {main} Dish"


def generate_quantities(ingredients, servings=1):
    quantities = {}
    for ing in ingredients:
        type_ = ingredient_info[ing]["type"]
        if type_ in ["vegetable","fruit"]:
            quantities[ing] = f"{random.randint(1,3)*servings} pcs"
        elif type_ == "protein":
            quantities[ing] = f"{random.randint(100,250)*servings} g"
        elif type_ == "grain":
            quantities[ing] = f"{random.randint(1,2)*servings} cups"
        elif type_ == "dairy":
            quantities[ing] = f"{random.randint(1,3)*servings} tbsp"
        else:
            quantities[ing] = f"{random.randint(1,2)*servings} tsp"
    return quantities


def generate_cooking_steps(ingredients):
    steps_stack = []
    steps_queue = Queue()

    steps_stack.append("Wash and prepare all ingredients.")
    if "onion" in ingredients: steps_stack.append("Chop onions finely.")
    if "garlic" in ingredients: steps_stack.append("Mince garlic.")
    if "chicken" in ingredients: steps_stack.append("Cook chicken until browned.")
    steps_stack.append("Add vegetables and spices, stir well.")
    steps_stack.append("Add grains if any, mix well.")
    steps_stack.append("Adjust seasoning and serve.")

    for step in steps_stack:
        steps_queue.put(step)

    # also return a simple list for display
    return steps_stack, steps_queue


def health_evaluation(ingredients):
    healthy = [i for i in ingredients if ingredient_info[i]["healthy"]]
    unhealthy = [i for i in ingredients if not ingredient_info[i]["healthy"]]
    score = len(healthy) - len(unhealthy)
    return healthy, unhealthy, score

# ----------------- STREAMLIT UI -----------------
st.set_page_config(page_title="AI Recipe Generator", layout="centered")
st.title("🍽️ AI Recipe Generator (Streamlit)")
st.write("Type ingredients separated by commas. The app will suggest corrections, generate quantities, cooking steps, and a health evaluation.")

with st.sidebar:
    st.header("Options")
    show_subs = st.checkbox("Show substitutions when available", value=True)
    max_suggestions = st.slider("Max autocomplete suggestions", 1, 10, 5)
    seed = st.number_input("Random seed (0 for random)", min_value=0, value=0)

if seed != 0:
    random.seed(seed)

ingredients_input = st.text_input("Enter ingredients (comma separated)", placeholder="e.g. rice, chicken, onion")
servings = st.number_input("Servings", min_value=1, value=1)

if st.button("Generate Recipe"):
    if not ingredients_input.strip():
        st.warning("Please enter at least one ingredient.")
    else:
        # parse
        raw_ings = [i.strip().lower() for i in ingredients_input.split(",") if i.strip()]
        known, unknown = filter_known(raw_ings)

        if unknown:
            st.info("We couldn't find some ingredients. Here are autocomplete suggestions:")
            for u in unknown:
                prefix = u[:2] if len(u) >= 2 else u
                suggestions = trie.autocomplete(prefix, limit=max_suggestions)
                if suggestions:
                    st.write(f"**{u}** → {', '.join(suggestions)}")
                else:
                    st.write(f"**{u}** → No suggestions found")

        # If nothing known, offer to continue with unknowns as-is (best effort)
        working_ings = known.copy()
        if not working_ings and unknown:
            # assume user wants to proceed with typed items
            working_ings = unknown.copy()
            st.warning("No exact matches in database — proceeding with the ingredients you typed (best-effort).")

        dish_name = generate_dish_name(working_ings)
        quantities = generate_quantities(working_ings, servings)
        steps_stack, steps_queue = generate_cooking_steps(working_ings)
        healthy, unhealthy, health_score = health_evaluation(working_ings)

        recipe_heap = []
        heappush(recipe_heap, (-health_score, dish_name))

        # Display
        st.subheader(f"Your Recipe: {dish_name}")

        if quantities:
            df_qty = pd.DataFrame(list(quantities.items()), columns=["Ingredient", "Quantity"] )
            st.table(df_qty)
        else:
            st.write("No recognized ingredients to show quantities.")

        st.subheader("Cooking Steps")
        for i, step in enumerate(steps_stack, 1):
            st.write(f"{i}. {step}")

        st.subheader("Health Analysis")
        st.write(f"Healthy ingredients: {healthy}")
        st.write(f"Less healthy / unknown health: {unhealthy}")
        st.write(f"Health score: {health_score}")

        if show_subs:
            st.subheader("Substitutions")
            any_subs = False
            for ing in working_ings:
                subs = get_substitute(ing)
                if subs:
                    any_subs = True
                    st.write(f"{ing} → {', '.join(subs)}")
            if not any_subs:
                st.write("No substitutions available for the selected ingredients.")

        # Downloadable text summary
        buf = io.StringIO()
        buf.write(f"Recipe: {dish_name}\n\n")
        buf.write("Ingredients:\n")
        for ing, qty in quantities.items():
            buf.write(f" - {ing}: {qty}\n")
        buf.write("\nSteps:\n")
        for i, step in enumerate(steps_stack, 1):
            buf.write(f"{i}. {step}\n")
        buf.write("\nHealth Analysis:\n")
        buf.write(f"Healthy: {healthy}\n")
        buf.write(f"Less healthy / unknown: {unhealthy}\n")
        buf.write(f"Health score: {health_score}\n")

        recipe_text = buf.getvalue()
        st.download_button("Download recipe as .txt", data=recipe_text, file_name="recipe.txt", mime="text/plain")

        # Provide the 'best' recipe name from heap
        best = heappop(recipe_heap)[1]
        st.success(f"Recipe Health Rank (best candidate): {best}")

st.markdown("---")
st.caption("Built with ❤️ — tweak ingredient lists in the script to expand the database.")
# --- Creative Additions: Cuisine Suggestion and Fun Fact ---

CUISINE_MAP = {
    "rice": "Asian",
    "quinoa": "South American",
    "pasta": "Italian",
    "paneer": "Indian",
    "chicken": "Global",
    "tofu": "Asian",
    "lentils": "Indian",
    "bread": "European",
    "oats": "American",
    "fish": "Mediterranean",
    "beans": "Mexican"
}

INGREDIENT_FUN_FACTS = {
    "rice": "Rice feeds more people worldwide than any other crop.",
    "quinoa": "Quinoa contains all nine essential amino acids—unique among grains!",
    "pasta": "Pasta was first recorded in Sicily around 1154.",
    "paneer": "Paneer is a staple protein source in many Indian vegetarian diets.",
    "chicken": "It’s believed that chicken farming began around 8000 years ago.",
    "tofu": "Tofu originated in China over 2000 years ago.",
    "lentils": "Lentils have been found in archaeological sites dating back to 8000 B.C.",
    "bread": "Bread is one of the earliest prepared foods.",
    "oats": "Oats are prized for their cholesterol-lowering effects.",
    "fish": "Omega-3s in fish are great for heart health!",
    "beans": "Some beans can help fix nitrogen in the soil!",
}

def suggest_cuisine(ingredients):
    for ing in ingredients:
        if ing in CUISINE_MAP:
            return CUISINE_MAP[ing]
    return "Fusion"


def get_fun_fact(ingredients):
    for ing in ingredients:
        if ing in INGREDIENT_FUN_FACTS:
            return INGREDIENT_FUN_FACTS[ing]
    return "Food connects cultures and brings joy to meals!"

# ---------------------------------------------

# ... inside your st.button("Generate Recipe"): section, after generating working_ings:

if working_ings:
    cuisine = suggest_cuisine(working_ings)
    st.info(f"🌏 **Suggested Cuisine:** {cuisine}")
    fact = get_fun_fact(working_ings)
    st.info(f"💡 **Did you know?** {fact}")

# (The rest of your recipe display continues as before)

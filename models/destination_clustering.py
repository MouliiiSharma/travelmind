from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from data.destinations import destinations


CATEGORIES = ["adventure", "food", "history", "nightlife", "nature", "budget"]


def profile_to_vector(profile_dict):
    return [profile_dict[category] for category in CATEGORIES]


def get_destination_names_and_vectors():
    destination_names = []
    destination_vectors = []

    for name, profile in destinations.items():
        destination_names.append(name)
        destination_vectors.append(profile_to_vector(profile))

    return destination_names, destination_vectors


def get_cluster_label_name(cluster_center):
    adventure, food, history, nightlife, nature, budget = cluster_center

    max_index = cluster_center.index(max(cluster_center))

    if max_index == 0:
        return "Adventure Explorers"
    elif max_index == 1:
        return "Food Lovers"
    elif max_index == 2:
        return "Culture Seekers"
    elif max_index == 3:
        return "Nightlife Travelers"
    elif max_index == 4:
        return "Nature Retreat Travelers"
    else:
        return "Budget-Conscious Travelers"


def train_destination_clusters(n_clusters=3):
    destination_names, destination_vectors = get_destination_names_and_vectors()

    scaler = StandardScaler()
    scaled_vectors = scaler.fit_transform(destination_vectors)

    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    cluster_ids = kmeans.fit_predict(scaled_vectors)

    cluster_summary = {}
    destination_cluster_map = {}

    for idx, destination_name in enumerate(destination_names):
        cluster_id = int(cluster_ids[idx])
        destination_cluster_map[destination_name] = cluster_id

    for cluster_id in range(n_clusters):
        cluster_destinations = [
            destination_names[i]
            for i in range(len(destination_names))
            if int(cluster_ids[i]) == cluster_id
        ]

        cluster_center_scaled = kmeans.cluster_centers_[cluster_id]
        cluster_center_original = scaler.inverse_transform([cluster_center_scaled])[0].tolist()

        cluster_label = get_cluster_label_name(cluster_center_original)

        cluster_summary[cluster_id] = {
            "label": cluster_label,
            "destinations": cluster_destinations,
            "center": {
                CATEGORIES[i]: round(cluster_center_original[i], 2)
                for i in range(len(CATEGORIES))
            }
        }

    return {
        "scaler": scaler,
        "kmeans": kmeans,
        "destination_cluster_map": destination_cluster_map,
        "cluster_summary": cluster_summary
    }


def predict_group_cluster(group_profile, clustering_model):
    group_vector = profile_to_vector(group_profile)
    scaler = clustering_model["scaler"]
    kmeans = clustering_model["kmeans"]
    cluster_summary = clustering_model["cluster_summary"]

    scaled_group_vector = scaler.transform([group_vector])
    predicted_cluster_id = int(kmeans.predict(scaled_group_vector)[0])

    return {
        "cluster_id": predicted_cluster_id,
        "label": cluster_summary[predicted_cluster_id]["label"],
        "destinations": cluster_summary[predicted_cluster_id]["destinations"],
        "center": cluster_summary[predicted_cluster_id]["center"]
    }


def get_destination_cluster_details(destination_name, clustering_model):
    destination_cluster_map = clustering_model["destination_cluster_map"]
    cluster_summary = clustering_model["cluster_summary"]

    cluster_id = destination_cluster_map[destination_name]

    return {
        "cluster_id": cluster_id,
        "label": cluster_summary[cluster_id]["label"],
        "destinations": cluster_summary[cluster_id]["destinations"],
        "center": cluster_summary[cluster_id]["center"]
    }
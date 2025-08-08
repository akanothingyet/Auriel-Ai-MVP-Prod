"""
Action Recognition Data Models - Phase 9.4
Data structures for action recognition system
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
from enum import Enum
import numpy as np

class ActionCategory(Enum):
    """Action categories for classification"""
    DANCE_MOVE = "dance_move"
    GESTURE = "gesture"
    SPORT_ACTION = "sport_action"
    VIRAL_CHALLENGE = "viral_challenge"
    FACIAL_EXPRESSION = "facial_expression"
    HAND_GESTURE = "hand_gesture"
    BODY_MOVEMENT = "body_movement"
    INTERACTION = "interaction"
    OTHER = "other"

class ViralDanceType(Enum):
    """Specific viral dance categories"""
    TIKTOK_DANCE = "tiktok_dance"
    RENEGADE = "renegade"
    WAP = "wap"
    SAVAGE = "savage"
    CORVETTE_CORVETTE = "corvette_corvette"
    BUSS_IT = "buss_it"
    UP = "up"
    CUSTOM_DANCE = "custom_dance"
    UNKNOWN_VIRAL = "unknown_viral"

@dataclass
class ActionDetection:
    """Individual action detection result"""
    action_id: int
    action_name: str
    category: ActionCategory
    confidence: float
    start_time: float
    end_time: float
    duration: float
    bounding_box: Optional[Tuple[int, int, int, int]] = None
    keypoints: Optional[List[Tuple[float, float]]] = None
    viral_score: float = 0.0
    engagement_prediction: float = 0.0
    is_viral_dance: bool = False
    viral_dance_type: Optional[ViralDanceType] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class SkeletonData:
    """Skeleton pose data for action recognition"""
    keypoints: List[Tuple[float, float, float]]  # (x, y, confidence)
    frame_number: int
    timestamp: float
    person_id: int
    pose_confidence: float
    joints_visibility: List[bool]

@dataclass
class ActionRecognitionRequest:
    """Request structure for action recognition"""
    request_id: str
    video_file_path: str
    detection_threshold: float = 0.5
    enable_viral_detection: bool = True
    enable_skeleton_analysis: bool = True
    target_actions: Optional[List[str]] = None
    temporal_localization: bool = True
    batch_size: int = 8
    max_clip_duration: float = 30.0
    min_action_duration: float = 0.5
    integration_options: Dict[str, Any] = field(default_factory=dict)

@dataclass
class ActionRecognitionResult:
    """Result structure for action recognition"""
    request_id: str
    total_actions: int
    detected_actions: List[ActionDetection]
    processing_time: float
    video_duration: float
    frame_rate: float
    model_version: str
    confidence_threshold: float
    viral_actions_count: int
    skeleton_data: Optional[List[SkeletonData]] = None
    temporal_segments: List[Dict[str, Any]] = field(default_factory=list)
    performance_metrics: Dict[str, float] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class ViralDanceResult:
    """Result structure for viral dance detection"""
    dance_name: str
    dance_type: ViralDanceType
    confidence: float
    start_time: float
    end_time: float
    duration: float
    viral_score: float
    engagement_prediction: float
    key_movements: List[str]
    difficulty_level: str
    platform_popularity: Dict[str, float]  # platform -> popularity score
    similar_dances: List[str]
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class TemporalLocalizationResult:
    """Result structure for temporal action localization"""
    action_segments: List[Dict[str, Any]]
    temporal_boundaries: List[Tuple[float, float]]
    action_timeline: Dict[str, List[Tuple[float, float]]]
    peak_moments: List[Dict[str, Any]]
    engagement_curve: List[float]
    optimal_clip_points: List[Dict[str, Any]]

# Kinetics-400 Action Categories (400+ actions)
KINETICS_400_CATEGORIES = [
    "abseiling", "air_drumming", "answering_questions", "applauding", "applying_cream",
    "archery", "arm_wrestling", "arranging_flowers", "assembling_computer", "auctioning",
    "baby_waking_up", "baking_cookies", "balloon_blowing", "bandaging", "barbequing",
    "bartending", "beatboxing", "bee_keeping", "belly_dancing", "bench_pressing",
    "bending_back", "bending_metal", "biking_through_snow", "blasting_sand", "blowing_glass_fire",
    "blowing_leaves", "blowing_nose", "blowing_out_candles", "bobsledding", "bookbinding",
    "bouncing_on_trampoline", "bowling", "braiding_hair", "breading_or_breadcrumbing",
    "breakdancing", "brush_painting", "brushing_hair", "brushing_teeth", "building_cabinet",
    "building_shed", "bungee_jumping", "busking", "canoeing_or_kayaking", "capoeira",
    "carrying_baby", "cartwheeling", "carving_pumpkin", "catching_fish", "catching_or_throwing_baseball",
    "catching_or_throwing_frisbee", "catching_or_throwing_softball", "celebrating", "changing_oil",
    "changing_wheel", "checking_tires", "cheerleading", "chopping_wood", "clapping",
    "clay_pottery_making", "clean_and_jerk", "cleaning_floor", "cleaning_gutters", "cleaning_pool",
    "cleaning_shoes", "cleaning_toilet", "cleaning_windows", "climbing_a_rope", "climbing_ladder",
    "climbing_tree", "contact_juggling", "cooking_chicken", "cooking_egg", "cooking_on_campfire",
    "cooking_sausages", "counting_money", "country_line_dancing", "cracking_neck", "crawling_baby",
    "crocheting", "crossing_river", "crying", "curling_hair", "cutting_nails", "cutting_pineapple",
    "cutting_watermelon", "dancing_ballet", "dancing_charleston", "dancing_gangnam_style",
    "dancing_macarena", "deadlifting", "decorating_the_christmas_tree", "digging", "dining",
    "disc_golfing", "diving_cliff", "dodgeball", "doing_aerobics", "doing_laundry", "doing_nails",
    "drawing", "dribbling_basketball", "drinking", "drinking_beer", "drinking_shots", "driving_car",
    "driving_tractor", "drop_kicking", "drumming_fingers", "dunking_basketball", "dying_hair",
    "eating_burger", "eating_cake", "eating_carrots", "eating_chips", "eating_doughnuts",
    "eating_hotdog", "eating_ice_cream", "eating_spaghetti", "eating_watermelon", "egg_hunting",
    "exercising_arm", "exercising_with_an_exercise_ball", "extinguishing_fire", "faceplanting",
    "feeding_birds", "feeding_fish", "feeding_goats", "filling_eyebrows", "finger_snapping",
    "fixing_hair", "flipping_pancake", "flying_kite", "folding_clothes", "folding_napkins",
    "folding_paper", "front_raises", "frying_vegetables", "garbage_collecting", "gargling",
    "getting_a_haircut", "getting_a_tattoo", "giving_or_receiving_award", "golf_chipping",
    "golf_driving", "golf_putting", "grinding_meat", "grooming_dog", "grooming_horse",
    "gymnastics_tumbling", "hammer_throw", "headbanging", "headbutting", "high_jump",
    "high_kick", "hitting_baseball", "hockey_stop", "holding_snake", "hopscotch", "hoverboarding",
    "hugging", "hula_hooping", "hurling_sport", "ice_climbing", "ice_fishing", "ice_skating",
    "ironing", "javelin_throw", "jetskiing", "jogging", "juggling_balls", "juggling_fire",
    "juggling_soccer_ball", "jumping_into_pool", "jumpstyle_dancing", "kicking_field_goal",
    "kicking_soccer_ball", "kissing", "kitesurfing", "knitting", "krumping", "laughing",
    "laying_bricks", "long_jump", "lunge", "making_a_cake", "making_a_sandwich", "making_bed",
    "making_jewelry", "making_pizza", "making_snowman", "making_sushi", "making_tea",
    "marching", "massaging_back", "massaging_feet", "massaging_legs", "massaging_person's_head",
    "milking_cow", "mopping_floor", "motorcycling", "moving_furniture", "mowing_lawn",
    "news_anchoring", "opening_bottle", "opening_present", "paragliding", "parasailing",
    "parkour", "passing_American_football_in_game", "passing_American_football_not_in_game",
    "peeling_apples", "peeling_potatoes", "petting_animal_not_cat", "petting_cat", "picking_fruit",
    "planting_trees", "plastering", "playing_accordion", "playing_badminton", "playing_bagpipes",
    "playing_basketball", "playing_bass_guitar", "playing_cards", "playing_cello", "playing_chess",
    "playing_clarinet", "playing_controller", "playing_cricket", "playing_cymbals", "playing_didgeridoo",
    "playing_drums", "playing_flute", "playing_guitar", "playing_harmonica", "playing_harp",
    "playing_ice_hockey", "playing_keyboard", "playing_kickball", "playing_monopoly", "playing_organ",
    "playing_paintball", "playing_piano", "playing_poker", "playing_recorder", "playing_saxophone",
    "playing_squash_or_racquetball", "playing_tennis", "playing_trombone", "playing_trumpet",
    "playing_ukulele", "playing_violin", "playing_volleyball", "playing_xylophone", "pole_vault",
    "presenting_weather_forecast", "pull_ups", "pumping_fist", "pumping_gas", "punching_bag",
    "punching_person_boxing", "push_up", "pushing_car", "pushing_cart", "pushing_wheelchair",
    "reading_book", "reading_newspaper", "recording_music", "riding_a_bike", "riding_camel",
    "riding_elephant", "riding_mechanical_bull", "riding_mountain_bike", "riding_mule",
    "riding_or_walking_with_horse", "riding_scooter", "riding_unicycle", "ripping_paper",
    "robot_dancing", "rock_climbing", "rock_scissors_paper", "rolling_pastry", "running_on_treadmill",
    "sailing", "salsa_dancing", "sanding_floor", "scrambling_eggs", "scuba_diving", "setting_table",
    "shaking_hands", "shaking_head", "sharpening_knives", "sharpening_pencil", "shaving_head",
    "shaving_legs", "shearing_sheep", "shining_shoes", "shooting_basketball", "shooting_goal_soccer",
    "shot_put", "shoveling_snow", "shredding_paper", "shuffling_cards", "side_kick", "sign_language_interpreting",
    "singing", "situp", "skateboarding", "ski_jumping", "skiing_crosscountry", "skiing_not_slalom_or_crosscountry",
    "skiing_slalom", "skipping_rope", "skydiving", "slacklining", "slapping", "sled_dog_racing",
    "smoking", "smoking_hookah", "snatch_weight_lifting", "sneezing", "sniffing", "snorkeling",
    "snowboarding", "snowkiting", "snowmobiling", "somersaulting", "spinning_poi", "spray_painting",
    "spraying", "springboard_diving", "squat", "sticking_tongue_out", "stomping_grapes", "stretching_arm",
    "stretching_leg", "strumming_guitar", "surfing_crowd", "surfing_water", "sweeping_floor",
    "swimming_backstroke", "swimming_breast_stroke", "swimming_butterfly_stroke", "sword_fighting",
    "tackling", "tai_chi", "taking_a_shower", "tango_dancing", "tap_dancing", "tapping_guitar",
    "tapping_pen", "tasting_beer", "tasting_food", "testifying", "texting", "throwing_axe",
    "throwing_ball", "throwing_discus", "tickling", "tobogganing", "tossing_coin", "tossing_salad",
    "training_dog", "trapezing", "trimming_or_shaving_beard", "trimming_shrubs", "triple_jump",
    "tying_bow_tie", "tying_knot_not_on_a_tie", "tying_tie", "unboxing", "unloading_truck",
    "using_computer", "using_remote_controller_not_gaming", "using_segway", "vault", "waiting_in_line",
    "walking_the_dog", "washing_dishes", "washing_feet", "washing_hair", "washing_hands",
    "water_skiing", "water_sliding", "watering_plants", "waxing_back", "waxing_chest",
    "waxing_eyebrows", "waxing_legs", "weighing_oneself", "welding", "whistling", "windsurfing",
    "wrapping_present", "wrestling", "writing", "yawning", "yoga", "zumba"
]

# Viral Dance Move Categories
VIRAL_DANCE_CATEGORIES = [
    "renegade", "savage", "wap", "corvette_corvette", "buss_it", "up", "hit_or_miss",
    "orange_justice", "floss", "take_the_l", "best_mates", "fresh", "scenario", "woah",
    "git_up", "juju_on_that_beat", "running_man_challenge", "mannequin_challenge",
    "bottle_flip", "dabbing", "gangnam_style", "harlem_shake", "cupid_shuffle",
    "cha_cha_slide", "electric_slide", "macarena", "dougie", "stanky_leg",
    "jerkin", "tootsie_roll", "cabbage_patch", "robot", "moonwalk"
]
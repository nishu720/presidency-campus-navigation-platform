export type UserRole = "visitor" | "student" | "faculty" | "admin";
export type LanguageCode = "en" | "kn" | "hi" | "ta" | "te" | "ml";
export type AlgoType = "dijkstra" | "astar";
export type WeightMode = "distance" | "time";
export type WeatherType = "clear" | "rain" | "hot";
export type TimeSlotType = "offpeak" | "morning" | "lunch";

export interface LivePosition {
  x_px: number;
  y_px: number;
  buildingId?: string;
  floor?: number; // 0 = Ground Floor, 1 = First Floor
  indoorRoomId?: string;
  indoorNodeId?: string;
  locationType?: "indoor" | "entrance" | "outdoor";
  label?: string;
}

export interface AuthUser {
  id: number;
  username: string;
  email: string;
  full_name: string;
  role: "student" | "faculty" | "admin";
  department: string;
  reg_no: string;
  is_active: boolean;
  created_at?: string;
}

export interface CampusNode {
  id: string;
  node_num: number;
  name: string | null;
  category: string;
  x_px: number;
  y_px: number;
  lat: number | null;
  lon: number | null;
  description: string;
  accessibility_info: string;
  is_accessible: boolean;
  is_restricted: boolean;
}

export interface CampusEdge {
  id: number;
  edge_code: string;
  source_id: string;
  target_id: string;
  distance_m: number;
  pathway_type: "ave" | "r" | "f";
  road_name: string;
  is_one_way: boolean;
  is_accessible: boolean;
  is_closed: boolean;
  maintenance_status: "open" | "damaged" | "maintenance" | "restricted";
  restriction_note: string;
}

export interface BuildingData {
  id: string;
  name: string;
  x_px: number;
  y_px: number;
  width_px: number;
  height_px: number;
  floors: number;
  has_lift: boolean;
  has_ramp: boolean;
  description: string;
}

export interface ParkingLotData {
  id: string;
  x_px: number;
  y_px: number;
  width_px: number;
  height_px: number;
  vehicle_kind: "bike" | "car";
  fill_ratio: number;
  capacity_label: string;
}

export interface CampusConfig {
  scale3D: number;
  metersPerPixel: number;
  mapWidth: number;
  mapHeight: number;
  tourUrl: string;
  gpsBounds: { latN: number; latS: number; lonW: number; lonE: number };
  universityName: string;
  address: string;
  helpline: string;
}

export interface MLBenchmark {
  model: string;
  baseline: string;
  dataset_samples: number;
  train_samples: number;
  test_samples: number;
  rf_mae_sec: number;
  rf_rmse_sec: number;
  rf_r2: number;
  lr_mae_sec: number;
  lr_rmse_sec: number;
  lr_r2: number;
  features: string[];
  trained_and_evaluated: boolean;
}

export interface AnnouncementItem {
  id: number;
  title: string;
  body: string;
  target_role: string;
  priority: string;
  created_at: string;
}

export interface CampusGraphSnapshot {
  config: CampusConfig;
  ml_benchmark: MLBenchmark;
  nodes: CampusNode[];
  edges: CampusEdge[];
  buildings: BuildingData[];
  parking_lots: ParkingLotData[];
  announcements: AnnouncementItem[];
}

export interface RouteStep {
  road: string;
  pathway_type: string;
  distance_m: number;
  time_sec: number;
  from_id: string;
  from_name: string;
  to_id: string;
  to_name: string;
  turn: "start" | "straight" | "slightL" | "left" | "slightR" | "right" | "uturn";
  passes: string[];
  localized_text: string;
  speech_text?: string;
}

export interface RouteOption {
  index: number;
  route_type: string;
  label: string;
  algorithm: string;
  via_summary: string;
  path: string[];
  edge_ids: number[];
  edge_codes: string[];
  cost: number;
  distance_m: number;
  time_sec: number;
  formatted_time: string;
  footsteps: number;
  turns_count: number;
  visited_order: string[];
  visited_count: number;
  relaxations: number;
  directions: RouteStep[];
  summary_text: string;
  speech_summary?: string;
}

export interface RouteResponse {
  found: boolean;
  source_id: string;
  source_name: string;
  destination_id: string;
  destination_name: string;
  routes: RouteOption[];
  message: string;
  ml_benchmark: MLBenchmark;
}

export interface ChatbotResponse {
  reply: string;
  speech_text: string;
  intent: string;
  language: LanguageCode;
  was_answered: boolean;
  action: {
    type: "navigate" | "open_tour" | "simulate_walk" | "open_indoor";
    source_id?: string;
    destination_id?: string;
    building_id?: string;
    room_id?: string;
    mode?: "auto" | "stairs" | "lift";
  } | null;
  navigation: RouteResponse | null;
  kb_sources: string[];
  translation_validation?: {
    valid: boolean;
    fallback_used: boolean;
    issues: string[];
  };
}

export interface LanguageOption {
  code: LanguageCode;
  name: string;
  native: string;
  bcp47: string;
  gtts: string;
  sample_prompt: string;
}

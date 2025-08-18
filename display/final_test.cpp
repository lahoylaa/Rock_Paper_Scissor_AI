#include <iostream>
#include <thread>
#include <string>
#include <mutex>
#include <chrono> // Time header
#include <unistd.h>

// Aditional Imports
#include <opencv2/opencv.hpp>
#include <nlohmann/json.hpp>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <sys/socket.h>
#include <map>
#include <utility>
#include <atomic>

using namespace cv;

/* Display Size */
int expected_width = 1920;
int expected_height = 1080;

/* Global Defininations */
#define VIDEO_PORT 5000
#define METADATA_PORT 5001

const int IDLE = 0;
const int COUNTDOWN = 1;
const int COMPARE = 2;
const int RESULT_DISPLAY = 3;

const int video_port = 5000;
const int metadata_port = 5001;

using json = nlohmann::json;

std::mutex frame_mutex, metadata_mutex;
cv::Mat latest_frame;
json latest_metadata;
std::chrono::steady_clock::time_point metadata_timestamp;

int receive_width = 1920;
int screen_height = 1080;
int screen_width = 1920;

std::string hud_text = "";

int font = cv::FONT_HERSHEY_DUPLEX;

// Testing
// FontQt font = fontQt("Arial", 32, Scalar(255,255,255), QT_FONT_NORMAL, QT_STYLE_NORMAL, 0);


std::atomic<bool> game_enable(false);

const std::string metadata_ip = "0.0.0.0";

/* Frame Variables */
const int target_width = 1920;
const int target_height = 1080;

std::atomic<bool> running(true);

// HUD_COLOR = (126, 126, 57)
cv::Scalar hud_color(126, 126, 57);
cv::Scalar text_color(255, 255, 255); // White
cv::Scalar ai_box_color(255, 0, 255); // Purple

int ai_text_font = cv::FONT_HERSHEY_DUPLEX;

int player1_score = 0;
int player2_score = 0;

int gameState = IDLE;

std::atomic<bool> go_detected(false);
std::atomic<bool> stop_detected(false);

// Gstreamer Pipeline
const std::string gst_str = "udpsrc port=" + std::to_string(VIDEO_PORT) +
                            " caps=\"application/x-rtp, encoding-name=JPEG, payload=26\" ! "
                            "rtpjpegdepay ! jpegdec ! videoconvert ! appsink sync=false async=false drop=true max-buffers=1";

// UI Functions
void update_ui(cv::Mat &frame);
void setup_ui(cv::Mat &frame);

// Metadata Receiver
void udp_listener(void);

// Frame Reader
void video_capture(void);

// Helper
std::string get_winner_text(int winner);
int get_winner(const std::string &gesture1, const std::string &gesture2);

void gameMechanics(void);

int center_x = 0;

std::string player_1_gesture = "";
std::string player_2_gesture = "";

struct GestureHistory
{
    int count = 0;
    std::string gesture = "";
};

GestureHistory player1_history;
GestureHistory player2_history;

int go_cls_count = 0;
int stop_cls_count = 0;

int player_detection_stable_frames = 0;

std::string start_game[4] = {"Rock", "Paper", "Scissors", "Shoot!"};

#define GO_STOP_DETECTION_THRESHOLD 30
#define PLAYER_DETECTION_THRESHOLD 20
#define COMPARISON_STABILITY_THRESHOLD 20

std::chrono::duration<double> word_duration = std::chrono::duration<double>(0.75);
std::chrono::duration<double> result_display_duration = std::chrono::duration<double>(1.0);

int x_offset = 0;
int y_offset = -150;

// Create the rectangle for the HUD
cv::Mat hud(150, target_width, CV_8UC3, hud_color);

std::string prev_hud_text = "";
int prev_score1 = -1;
int prev_score2 = -1;

int main(void)
{

    // Create frame based on screen res
    cv::Mat display_frame(1080, 1920, CV_8UC3, cv::Scalar(0, 0, 0));
    setup_ui(display_frame);

    // Start the thread stuff
    std::thread video_thread(video_capture);   // video
    std::thread metadata_thread(udp_listener); // metadata

    // OpenCV fullscreen settings
    cv::namedWindow("AI Demo", cv::WINDOW_NORMAL);
    cv::setWindowProperty("AI Demo", cv::WND_PROP_FULLSCREEN, cv::WINDOW_FULLSCREEN);

    // Time stuff
    std::chrono::steady_clock::time_point game_start_time;
    std::chrono::steady_clock::duration elapsed_time;
    std::chrono::steady_clock::time_point result_start_time;

    int index;

    int winner = 0;

    while (running)
    {

        // Video thread captures
        cv::Mat frame_copy;
        {
            std::lock_guard<std::mutex> lock(frame_mutex);
            if (latest_frame.empty())
            {
                frame_copy = cv::Mat::zeros(screen_height - 150, screen_width, CV_8UC3);
            }
            else
            {
                frame_copy = latest_frame;
            }
        }

        // Metadata thread captures
        json metadata_copy;
        std::chrono::steady_clock::time_point ts_copy;
        {
            std::lock_guard<std::mutex> lock(metadata_mutex);
            metadata_copy = latest_metadata;
            ts_copy = metadata_timestamp;
        }

        // Reset the player gestures
        player_1_gesture = "";
        player_2_gesture = "";


        /*
        FIX: Need to add fps buffering for bounding boxes when jamming the video frames
        */
        for (auto &det : metadata_copy)
        {

            int x1 = det["x1"];
            int y1 = det["y1"];
            int x2 = det["x2"];
            int y2 = det["y2"];

            x1 = x1 + x_offset;
            x2 = x2 + x_offset;

            y1 = y1 + y_offset;
            y2 = y2 + y_offset;

            std::string cls = det["class"];
            double conf = det["conf"];

            std::string label = cls + " " + std::to_string(conf);

            // Draw the rectangle box
            cv::rectangle(frame_copy, cv::Point(x1, y1), cv::Point(x2, y2), ai_box_color, 2);
            cv::putText(frame_copy, label, cv::Point(x1, y1 - 10), font, 0.6, ai_box_color, 2);

            // Check game enabled
            if (cls == "Go")
            {
                go_detected = true;
                continue;
            }
            else if (cls == "Stop")
            {
                stop_detected = true; // FIXED HERE
                continue;
            }

            // Figure out the center stuff
            center_x = int((x1 + x2) / 2);
            if (center_x < int(receive_width / 2))
            {
                player_1_gesture = cls;
            }
            else
            {
                player_2_gesture = cls;
            }
        } // end of metadata

        // Check if Go/Stop detected
        if (go_detected == true)
        {
            go_cls_count++;
            if (go_cls_count >= GO_STOP_DETECTION_THRESHOLD)
            {
                game_enable = true;
            }
            go_detected = false;
        }
        else
        {
            go_cls_count = 0;
        }

        if (stop_detected == true)
        {
            stop_cls_count++;
            if (stop_cls_count >= GO_STOP_DETECTION_THRESHOLD)
            {
                game_enable = false;
            }
            stop_detected = false;
        }
        else
        {
            stop_cls_count = 0;
        }

        if (game_enable == true)
        {
            switch (gameState)
            {
            case IDLE:
            {
                if (!player_1_gesture.empty() && !player_2_gesture.empty())
                {
                    player_detection_stable_frames++;
                    hud_text = "Waiting for players";
                    if (player_detection_stable_frames >= PLAYER_DETECTION_THRESHOLD)
                    {
                        gameState = COUNTDOWN;
                        game_start_time = std::chrono::steady_clock::now();
                        index = 0;
                        player_detection_stable_frames = 0;
                    }
                }
                else
                {
                    player_detection_stable_frames = 0;
                    hud_text = "Waiting for players";
                }
                break;
            }

            case COUNTDOWN:
            {
                elapsed_time = std::chrono::steady_clock::now() - game_start_time;
                double seconds_elapsed = std::chrono::duration_cast<std::chrono::duration<double>>(elapsed_time).count();
                index = static_cast<int>(seconds_elapsed / word_duration.count());

                if (index < 4)
                {
                    hud_text = start_game[index];
                }
                else
                {
                    gameState = COMPARE;
                }
                break;
            }

            case COMPARE:
            {
                // Stability check
                if (player_1_gesture == player1_history.gesture)
                {
                    player1_history.count++;
                }
                else
                {
                    player1_history.gesture = player_1_gesture;
                    player1_history.count = 1;
                }

                if (player_2_gesture == player2_history.gesture)
                {
                    player2_history.count++;
                }
                else
                {
                    player2_history.gesture = player_2_gesture;
                    player2_history.count = 1;
                }

                if (!player_1_gesture.empty() && !player_2_gesture.empty())
                {
                    if ((player1_history.count >= COMPARISON_STABILITY_THRESHOLD) &&
                        (player2_history.count >= COMPARISON_STABILITY_THRESHOLD))
                    {
                        winner = get_winner(player_1_gesture, player_2_gesture);
                        hud_text = get_winner_text(winner);

                        if (winner == 1)
                        {
                            player1_score++;
                        }
                        else if (winner == 2)
                        {
                            player2_score++;
                        }

                        result_start_time = std::chrono::steady_clock::now();
                        gameState = RESULT_DISPLAY;
                    }
                }
                break;
            }

            case RESULT_DISPLAY:
            {
                if ((std::chrono::steady_clock::now() - result_start_time) >= result_display_duration)
                {
                    gameState = IDLE;
                    player1_history.gesture = "";
                    player1_history.count = 0;
                    player2_history.gesture = "";
                    player2_history.count = 0;
                }
                break;
            }
            }
        }
        else
        {
            // reset everything
            player1_score = 0;
            player2_score = 0;
            player_1_gesture = "";
            player_2_gesture = "";
            hud_text = "Rock Paper Scissors";
        }

        frame_copy.copyTo(display_frame(cv::Rect(0, 150, receive_width, 1080 - 150)));

        update_ui(display_frame);

        cv::imshow("AI Demo", display_frame);

        if (cv::waitKey(1) == 'q')
        {
            running = false;
            break;
        }
    }

    return 0;
}

std::string get_winner_text(int winner)
{
    switch (winner)
    {
    case 0:
        return "Tie!";
        break;
    case 1:
        return "Player 1 wins!";
        break;
    case 2:
        return "Player 2 wins!";
        break;
    default:
        return "Invalid Combination!";
    }
}

int get_winner(const std::string &gesture1, const std::string &gesture2)
{
    // Map of winning combinations
    std::map<std::pair<std::string, std::string>, int> outcomes = {
        {{"Rock", "Scissors"}, 1},
        {{"Scissors", "Paper"}, 1},
        {{"Paper", "Rock"}, 1},
        {{"Scissors", "Rock"}, 2},
        {{"Paper", "Scissors"}, 2},
        {{"Rock", "Paper"}, 2},
    };

    // Tie
    if (gesture1 == gesture2)
    {
        return 0;
    }

    auto it = outcomes.find({gesture1, gesture2});
    if (it != outcomes.end())
    {
        return it->second;
    }

    return -1; // Invalid input or combination
}
void udp_listener(void)
{
    int sockfd = socket(AF_INET, SOCK_DGRAM, 0);
    if (sockfd < 0)
    {
        std::cerr << "Failed to create socket\n";
        running = false;
        return;
    }

    sockaddr_in addr{};
    addr.sin_family = AF_INET;
    addr.sin_port = htons(metadata_port);
    addr.sin_addr.s_addr = INADDR_ANY;

    if (bind(sockfd, (struct sockaddr *)&addr, sizeof(addr)) < 0)
    {
        std::cerr << "Failed to bind socket\n";
        close(sockfd);
        running = false;
        return;
    }

    char buffer[65536];
    while (running)
    {
        ssize_t len = recvfrom(sockfd, buffer, sizeof(buffer), 0, nullptr, nullptr);
        if (len <= 0)
            continue;
        std::string json_str(buffer, buffer + len);
        try
        {
            json parsed = json::parse(json_str);
            if (!parsed.is_array())
            {
                std::cerr << "Received JSON is not an array\n";
                continue;
            }
            std::lock_guard<std::mutex> lock(metadata_mutex);
            latest_metadata = parsed;
            metadata_timestamp = std::chrono::steady_clock::now();
        }
        catch (const std::exception &e)
        {
            std::cerr << "JSON parse error: " << e.what()
                      << "\nRaw content: " << json_str << "\n";
        }
    }

    close(sockfd);
}

void video_capture(void)
{

    cv::VideoCapture cap(gst_str, cv::CAP_GSTREAMER);

    if (!cap.isOpened())
    {
        std::cerr << "Failed to open udp stream\n";
        running = false;
        return;
    }

    cv::Mat frame;

    while (running)
    {
        if (!cap.read(frame) || frame.empty())
        {
            std::cerr << "Frame read failed\n";
            std::this_thread::sleep_for(std::chrono::milliseconds(10));
            continue;
        }

        // Frame will come in as 1920x1080

        // Need a lock for the thread
        {
            std::lock_guard<std::mutex> lock(frame_mutex);
            // latest_frame = frame.clone();
            latest_frame = frame(cv::Rect(0, 150, screen_width, 1080 - 150));
        }
    }

    cap.release();
}

void update_ui(cv::Mat &frame)
{
    // Only update HUD image if the HUD content changed
    if (hud_text != prev_hud_text ||
        player1_score != prev_score1 ||
        player2_score != prev_score2)
    {

       // hud.setTo(hud_color); // Clear previous content

        int font = cv::FONT_HERSHEY_DUPLEX;
        double font_size = 2;
        int font_thickness = 2;
        int baseline = 0;

        // Update center title
        cv::Size text_size = cv::getTextSize("Rock Paper Scissors", font, font_size, font_thickness, &baseline);
        // Compute box width and height
        int label_w = text_size.width;
        int label_h = text_size.height + baseline;

        // Position: you already compute text_x, text_y
        int text_x = (receive_width - text_size.width) / 2;
        int text_y = (hud.rows - text_size.height + baseline / 2);

        // Define the ROI rectangle around text
        cv::Rect title_roi(text_x,
                           text_y - text_size.height - baseline / 2, // top-left y
                           label_w,
                           label_h + 10); // extra padding if needed

        // Clip ROI within HUD image bounds
        title_roi &= cv::Rect(0, 0, hud.cols, hud.rows);

        // Clear only that rectangle region
        hud(title_roi).setTo(hud_color);

        text_size = cv::getTextSize(hud_text, font, font_size, font_thickness, &baseline);
        text_x = (receive_width - text_size.width) / 2;
        text_y = (hud.rows - text_size.height + baseline / 2);
        cv::putText(hud, hud_text, cv::Point(text_x, text_y), font, font_size, text_color, font_thickness);

        // Update player scores
        std::string score1 = std::to_string(player1_score);
        std::string score2 = std::to_string(player2_score);

        cv::Size score_size = cv::getTextSize(score1, font, font_size, font_thickness, &baseline);

        int score_w = score_size.width;
        int score_h = score_size.height + baseline;

        int score1_x = 160;
        int score1_y = 130;

        int score2_x = receive_width - 160 - 30;
        int score2_y = 130;

        cv::Rect score_roi(score1_x, score1_y - score_size.height - baseline/2, score_w, score_h + 10);

        hud(score_roi).setTo(hud_color);

        
        cv::putText(hud, score1, cv::Point(score1_x, score1_y), font, font_size, text_color, font_thickness);


        score_size = cv::getTextSize(score2, font, font_size, font_thickness, &baseline);

        score_w = score_size.width;
        score_h = score_size.height + baseline;

        cv::Rect score2_roi(score2_x, score2_y - score_size.height - baseline/2, score_w, score_h + 10);

        hud(score2_roi).setTo(hud_color);
        
        cv::putText(hud, score2, cv::Point(score2_x, score2_y), font, font_size, text_color, font_thickness);

        // Store previous values
        prev_hud_text = hud_text;
        prev_score1 = player1_score;
        prev_score2 = player2_score;
    }

    // Stack HUD on top of video
    hud.copyTo(frame(cv::Rect(0, 0, hud.cols, hud.rows)));
}

void setup_ui(cv::Mat &frame)
{
    // Draw the hud once and never change the layout only the score in update_ui

    std::string title_text = "Rock Paper Scissors";
    int font = cv::FONT_HERSHEY_DUPLEX;
    double font_size = 2;
    int font_thickness = 2;
    int baseline = 0; // Declare an integer variable for the baseline
    cv::Size text_size = cv::getTextSize(title_text, font, font_size, font_thickness, &baseline);

    int text_x = (receive_width - text_size.width) / 2;
    int text_y = (hud.rows - text_size.height + (baseline / 2));
    cv::putText(hud, title_text, cv::Point(text_x, text_y), font, font_size, text_color, font_thickness);

    // Player Text
    cv::putText(hud, "Player 1", cv::Point(60, 60), font, font_size, text_color, font_thickness);

    text_size = cv::getTextSize("Player 2", font, font_size, font_thickness, &baseline);
    cv::putText(hud, "Player 2", cv::Point(receive_width - 60 - text_size.width, 60), font, font_size, text_color, font_thickness);

    // Scores
    cv::putText(hud, std::to_string(player1_score), cv::Point(160, 130), font, font_size, text_color, font_thickness);
    cv::putText(hud, std::to_string(player2_score), cv::Point(receive_width - 160 - 30, 130), font, font_size, text_color, font_thickness);

    // Place hud on top of video frame
    hud.copyTo(frame(cv::Rect(0, 0, hud.cols, hud.rows)));
}

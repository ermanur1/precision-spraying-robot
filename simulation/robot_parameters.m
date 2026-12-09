%% ROBOT PARAMETERS & SIMULATION SETUP
% This script defines ALL constants needed for the MATLAB/Simulink simulation
% Run this FIRST before running the Simulink model
% It creates variables that the Simulink model will access from workspace

clear all; close all; clc;

fprintf('\n===================================\n');
fprintf('Loading Robot Parameters...\n');
fprintf('===================================\n\n');

%% ROBOT PHYSICAL PARAMETERS
fprintf('Loading robot parameters...\n');

robot.mass = 40;                % kg (total robot mass)
robot.wheel_radius = 0.12;      % m (r = 0.12m)
robot.wheelbase = 0.5;          % m (distance between left and right wheels: s = 0.5m)
robot.length = 0.8;             % m (chassis length)
robot.width = 0.6;              % m (chassis width)
robot.height = 0.5;             % m (chassis height)
robot.inertia = 2.0;            % kg*m^2 (rotational inertia - estimated)

%% OPERATING PARAMETERS
fprintf('Loading operating parameters...\n');

control.nominal_velocity = 0.3;     % m/s (fixed operating speed v_b = 0.3 m/s)
control.max_acceleration = 0.5;     % m/s^2 (maximum acceleration limit)
control.max_angular_velocity = 2.5; % rad/s (maximum angular velocity - clamp)
control.motor_RPM_nominal = 24;     % RPM at 0.3 m/s (from kinematics)
control.acceleration_time = 2.0;    % s (time to reach full speed from rest)

%% MOTOR PARAMETERS (per motor)
fprintf('Loading motor parameters...\n');

motor.num_motors = 4;           % 2 drive motors + support, but control 2 drives
motor.rated_torque = 3.5;       % Nm (torque capability per motor)
motor.rated_power = 30;         % W (power per motor)
motor.Km = 2.5;                 % RPM/V (motor constant - speed constant)
motor.tau = 0.08;               % s (time constant of motor dynamics, 1st order)
motor.efficiency = 0.8;         % (drivetrain efficiency)

% Motor dynamics: Transfer function G(s) = Km / (tau*s + 1)
% This represents: omega_actual = Km / (tau*s + 1) * V_command

%% PID CONTROL PARAMETERS
fprintf('Loading PID parameters...\n');

pid.Kp = 1.0;           % proportional gain
pid.Ki = 0.08;          % integral gain
pid.Kd = 0.02;          % derivative gain
pid.Ts = 0.01;          % sampling time (0.01s = 100 Hz, 10x faster than 10 Hz control)
pid.I_max = 50;         % anti-windup saturation limit
pid.PWM_max = 255;      % maximum PWM value
pid.PWM_min = 0;        % minimum PWM value

%% NAVIGATION PARAMETERS
fprintf('Loading navigation control parameters...\n');

nav.heading_gain = 3.5;         % Kh: rad/s per radian of heading error
                                % ω_d = Kh * e_θ (proportional control on heading)
nav.max_omega = 2.5;            % rad/s (clamp angular velocity to this)
nav.min_omega = -2.5;           % rad/s (clamp angular velocity to this)
nav.heading_tolerance = 0.1;    % rad (tolerance for heading control)

%% FIELD PARAMETERS
fprintf('Loading field parameters...\n');

field.length = 10;              % m (field X dimension)
field.width = 6;                % m (field Y dimension)
field.row_spacing = 1.5;        % m (distance between crop rows)
field.num_rows = 4;             % number of crop rows
field.boundary_margin = 0.5;    % m (safety margin from field boundary)

%% WAYPOINTS FOR 4 CROP ROWS (Lawnmower Pattern)
fprintf('Defining 11 waypoints for 4 crop rows...\n');

% Lawnmower pattern: traverse each row in sequence
% 4 rows × 1.5m spacing = 0 m, 1.5 m, 3.0 m, 4.5 m
% Each row is 10 m long (X: 0 to 10)

waypoints = [
    0.0,  0.0;      % WP1:  Start of Row 1 (begin mission)
    10.0, 0.0;      % WP2:  End of Row 1
    10.0, 1.5;      % WP3:  Turn corner into Row 2
    0.0,  1.5;      % WP4:  Start Row 2 (traveling backward)
    0.0,  3.0;      % WP5:  Turn corner into Row 3
    10.0, 3.0;      % WP6:  Start Row 3 (traveling forward)
    10.0, 4.5;      % WP7:  Turn corner into Row 4
    0.0,  4.5;      % WP8:  Start Row 4 (traveling backward)
    0.0,  6.0;      % WP9:  Far end of Row 4
    5.0,  6.0;      % WP10: Middle of field
    5.0,  0.0;      % WP11: Return to parking area (near start)
];

traj.num_waypoints = size(waypoints, 1);
traj.waypoints = waypoints;

fprintf('  11 waypoints defined for complete field coverage\n');
fprintf('  Row 1 (Y=0.0m): WP1→WP2\n');
fprintf('  Row 2 (Y=1.5m): WP3→WP4\n');
fprintf('  Row 3 (Y=3.0m): WP5→WP6\n');
fprintf('  Row 4 (Y=4.5m): WP7→WP8→WP9→WP10→WP11\n\n');

%% TRAJECTORY PARAMETERS (Quintic Polynomial)
fprintf('Setting up trajectory generation...\n');

% For quintic trajectory between waypoints:
% p(t) = a5*t^5 + a4*t^4 + a3*t^3 + a2*t^2 + a1*t + a0
% with boundary conditions:
%   p(0) = p_start,  p(T) = p_end
%   p_dot(0) = 0,    p_dot(T) = v_desired
%   p_ddot(0) = 0,   p_ddot(T) = 0

traj.segment_duration = 5.0;    % s (time to traverse each waypoint segment)
                                % This assumes ~10m per 5s = 2 m/s for segment, 
                                % but actual velocity is controlled by motors
traj.short_segment_time = 2.0;  % s (time for short turns between rows: 1.5m)

% Quintic coefficients will be calculated in MATLAB Function block

%% OBSTACLE PARAMETERS (for LiDAR testing)
fprintf('Defining 3 obstacles for avoidance testing...\n');

% Obstacles are represented as circles: (x, y, radius)
% Robot will avoid if distance < safety_margin
obstacles.positions = [
    3.5,  1.5;      % Obstacle 1: In Row 1/2 area
    6.0,  3.0;      % Obstacle 2: In Row 3 area
    8.5,  4.5;      % Obstacle 3: In Row 4 area
];

obstacles.radii = [
    0.5;            % Radius of obstacle 1 (0.5 m)
    0.5;            % Radius of obstacle 2 (0.5 m)
    0.5;            % Radius of obstacle 3 (0.5 m)
];

obstacles.num_obstacles = size(obstacles.positions, 1);
obstacles.safety_margin = 0.2;  % m (add to radius for safety buffer)

fprintf('  3 obstacles defined for collision avoidance\n\n');

%% LIDAR PARAMETERS (for obstacle detection)
fprintf('Setting up LiDAR sensor model...\n');

lidar.scan_rate = 5;            % Hz (scan once per 0.2 seconds)
lidar.scan_period = 1/lidar.scan_rate;  % 0.2 seconds
lidar.max_range = 4.0;          % m (maximum detection range)
lidar.detection_threshold = 0.3; % m (minimum approach distance - safety margin)
lidar.angular_resolution = 1.0; % degrees (not critical for simulation)
lidar.num_rays = 360;           % number of scan rays

%% CAMERA PARAMETERS (for disease detection)
fprintf('Setting up camera model for disease detection...\n');

camera.FOV = 62.2;              % degrees (horizontal field of view)
camera.resolution_x = 640;      % pixels (horizontal resolution)
camera.resolution_y = 480;      % pixels (vertical resolution)
camera.center_x = 320;          % pixels (center pixel, X axis)
camera.center_y = 240;          % pixels (center pixel, Y axis)
camera.alpha = camera.FOV / camera.resolution_x;  % degrees per pixel

% Camera-to-servo mapping:
% Left camera:  theta_servo = 90 + (pixel_x - 320) * alpha degrees
% Right camera: theta_servo = 90 + (pixel_x - 320) * alpha degrees

fprintf('  Camera FOV: %.1f degrees\n', camera.FOV);
fprintf('  Resolution: %d×%d pixels\n', camera.resolution_x, camera.resolution_y);
fprintf('  Angular resolution: %.3f degrees/pixel\n\n', camera.alpha);

%% SERVO MOTOR PARAMETERS (for nozzle steering)
fprintf('Setting up servo motor for nozzle control...\n');

servo.min_angle = 0;            % degrees (minimum rotation)
servo.max_angle = 180;          % degrees (maximum rotation)
servo.center_angle = 90;        % degrees (straight ahead/center)
servo.response_time = 0.5;      % seconds (time constant for servo movement)
servo.max_speed = 60;           % degrees/second (rotation speed)

% Valid spraying angles: 45° to 135° (covers both cameras)
servo.left_camera_range = [45, 90];   % degrees
servo.right_camera_range = [90, 135]; % degrees

%% PUMP & SPRAY PARAMETERS
fprintf('Setting up pump and spray system...\n');

pump.flow_rate = 3.0;           % L/min (pump output rate)
pump.flow_rate_ls = pump.flow_rate / 60;  % L/s (convert to L/s)
pump.spray_duration = 5.0;      % seconds (duration of each spray event)
pump.tank_capacity = 2.0;       % liters (total tank capacity)
pump.volume_per_event = 0.25;   % liters (volume per spray event: 5s * 0.05 L/s)

fprintf('  Flow rate: %.1f L/min = %.4f L/s\n', pump.flow_rate, pump.flow_rate_ls);
fprintf('  Spray duration: %.1f seconds\n', pump.spray_duration);
fprintf('  Volume per event: %.2f liters\n\n', pump.volume_per_event);

%% DISEASE DETECTION EVENTS (5 events during mission)
fprintf('Defining 5 disease detection events...\n');

% Disease events: specific locations where CNN will detect disease
% Format: [x, y, camera (1=left, 2=right), pixel_x]

disease_events.x_pos =      [1.2;  2.8;  4.5;  6.2;  8.0];        % X coordinates
disease_events.y_pos =      [0.8;  1.5;  2.1;  3.8;  4.5];        % Y coordinates
disease_events.camera =     [1;    2;    1;    2;    1];          % which camera detects
disease_events.pixel_x =    [200;  440;  180;  460;  210];        % pixel position in frame
disease_events.expected_t = [42;   75;   105;  145;  175];        % approximate time (s)
disease_events.num_events = size(disease_events.x_pos, 1);

fprintf('  5 disease events:\n');
for i = 1:disease_events.num_events
    fprintf('    Event %d: (%.1f, %.1f) - Camera %d - Pixel %d\n', ...
        i, disease_events.x_pos(i), disease_events.y_pos(i), ...
        disease_events.camera(i), disease_events.pixel_x(i));
end
fprintf('\n');

%% SIMULATION PARAMETERS
fprintf('Setting simulation parameters...\n');

simulation.total_time = 300;           % seconds (5 minutes total simulation)
simulation.timestep = 0.001;           % seconds (1 kHz sampling for integration)
simulation.sample_time = 0.01;         % seconds (100 Hz for control loops)

% Rates
simulation.pid_rate = 100;             % Hz (PID controller update rate)
simulation.lidar_rate = 5;             % Hz (LiDAR scan rate)
simulation.control_rate = 10;          % Hz (overall control loop rate)

simulation.time_vector = 0:simulation.timestep:simulation.total_time;
simulation.num_samples = length(simulation.time_vector);

fprintf('  Total time: %.0f seconds\n', simulation.total_time);
fprintf('  Simulation timestep: %.4f seconds (%.0f Hz)\n', simulation.timestep, 1/simulation.timestep);
fprintf('  PID update rate: %.0f Hz\n', simulation.pid_rate);
fprintf('  LiDAR scan rate: %.0f Hz\n\n', simulation.lidar_rate);

%% PLOTTING & OUTPUT PARAMETERS
fprintf('Setting up output configuration...\n');

plot.save_figs = true;          % save figures as PNG files
plot.show_figs = true;          % display figures on screen
plot.output_dir = './results/'; % folder for output images
plot.fig_dpi = 300;             % resolution (dots per inch)
plot.fig_format = 'png';        % image format

% Create results folder if it doesn't exist
if ~exist(plot.output_dir, 'dir')
    mkdir(plot.output_dir);
    fprintf('  Created output directory: %s\n', plot.output_dir);
end

fprintf('  Output directory: %s\n', plot.output_dir);
fprintf('  Figure resolution: %d DPI\n', plot.fig_dpi);
fprintf('  Figure format: %s\n\n', plot.fig_format);

%% SUMMARY & VERIFICATION
fprintf('===================================\n');
fprintf('PARAMETER LOADING COMPLETE\n');
fprintf('===================================\n\n');

fprintf('Summary:\n');
fprintf('  Robot mass: %.0f kg\n', robot.mass);
fprintf('  Operating velocity: %.2f m/s\n', control.nominal_velocity);
fprintf('  Nominal RPM: %.0f RPM\n', control.motor_RPM_nominal);
fprintf('  Field: %.0f m × %.0f m\n', field.length, field.width);
fprintf('  Crop rows: %.0f rows × %.2f m spacing\n', field.num_rows, field.row_spacing);
fprintf('  Waypoints: %.0f points\n', traj.num_waypoints);
fprintf('  Obstacles: %.0f obstacles\n', obstacles.num_obstacles);
fprintf('  Disease events: %.0f events\n\n', disease_events.num_events);

fprintf('PID Control:\n');
fprintf('  Kp = %.2f, Ki = %.4f, Kd = %.4f\n', pid.Kp, pid.Ki, pid.Kd);
fprintf('  Update rate: %.0f Hz\n', simulation.pid_rate);
fprintf('  Motor time constant: %.3f s\n\n', motor.tau);

fprintf('Navigation Control:\n');
fprintf('  Heading gain (Kh): %.2f rad/s/rad\n', nav.heading_gain);
fprintf('  Max angular velocity: ±%.2f rad/s\n\n', nav.max_omega);

fprintf('✓ All parameters loaded successfully!\n');
fprintf('✓ Ready to run Simulink simulation\n');
fprintf('✓ Next step: Run robot_simulation.slx\n\n');

%% Save parameters to MAT file (optional backup)
% save('robot_parameters.mat', 'robot', 'control', 'motor', 'pid', 'nav', ...
%      'field', 'waypoints', 'traj', 'obstacles', 'lidar', 'camera', 'servo', ...
%      'pump', 'disease_events', 'sim', 'plot');
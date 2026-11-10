package moodlesync

// Config is the moodle-sync service configuration.
type Config struct {
	MoodleURL   string `env:"MOODLE_URL,required"`
	MoodleToken string `env:"MOODLE_TOKEN,required"`
	DatabaseURL string `env:"DATABASE_URL,required"`
}

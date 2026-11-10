package main

import (
	"log"

	"github.com/botagickcm/study-agent/internal/moodlesync"
	"github.com/botagickcm/study-agent/internal/platform/config"
)

func main() {
	cfg, err := config.Load[moodlesync.Config]()
	if err != nil {
		log.Fatal(err)
	}
	_ = cfg // TODO: wire up moodle client and sync loop
}

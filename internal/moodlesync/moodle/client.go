package moodle

import (
	"fmt"
	"net/http"
)

type ApiError struct {
	Function  string
	Code      string
	Exception string
	Message   string
}

func (e *ApiError) Error() string {
	return fmt.Sprintf("moodle %s: %s (%s)", e.Function, e.Code, e.Message)
}

func (e *ApiError) IsValisToken() bool {
	return e.Code == "Invalidtoken"
}

type Client struct {
	baseUrl string
	token   string
	http    *http.Client
}

// func New(baseUrl, token string) *Client {
// 	transport := &http.Transport{}

// }
